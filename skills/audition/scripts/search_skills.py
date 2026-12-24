#!/usr/bin/env python3
"""Search skill registries for candidates, rank by adoption, and inspect local skills.

Two sources, zero external dependencies (stdlib only):

- skills.sh (default): wraps the skills.sh CLI (`npx skills find <query>`)
  and ranks by install count (adoption is the strongest public quality
  signal), the order the audition loop tries candidates in. When skills.sh
  returns fewer than LOW_RESULTS candidates, GitHub search runs
  automatically as a fallback.
- github: the GitHub Search API via urllib.request. Repository search
  works without auth (tight rate limits); an optional GITHUB_TOKEN env var
  raises the limits and unlocks code search for repos that actually
  contain a SKILL.md. Forks/archived are filtered out; skill-topic repos
  (agent-skills, claude-skills, codex-skills) are prioritised, then ranked
  by stars and recent pushed_at.
- all: both sources, merged and deduplicated by owner/repo.

Stars and installs are different metrics and are never mixed into one
number: every candidate is tagged with its `source` and
`audit_required: true` — GitHub-sourced candidates must pass
audit_skill.py before any install or execution, like every candidate.
Search only discovers; it never installs or runs anything.

Usage:
    python3 search_skills.py "cad step stl"
    python3 search_skills.py "cad step stl" --json --limit 5
    python3 search_skills.py --installed --json
    python3 search_skills.py "logo design" --source github
    python3 search_skills.py "logo design" --source all
    python3 search_skills.py --parse-file find-output.txt   # offline/tests
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import memory
from _console import use_utf8

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")

# Lines look like:  earthtojake/text-to-cad@cad 16.8K installs
CANDIDATE_RE = re.compile(
    r"^(?P<id>[\w.\-]+/[\w.\-]+@[\w.\-]+)\s+(?P<installs>[\d.,]+[KMB]?)\s+installs?\s*$",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+")

LOW_RESULTS = 3  # skills.sh results below this trigger the GitHub fallback
SKILL_TOPICS = ("agent-skills", "claude-skills", "codex-skills")
GITHUB_API = "https://api.github.com"


class GitHubSearchError(Exception):
    """GitHub search failed (rate limit, auth, network, bad response)."""

DEFAULT_SKILL_DIRS = (
    os.path.join(".agents", "skills"),
    os.path.join(".claude", "skills"),
    os.path.join(".cursor", "skills"),
    os.path.join(".codex", "skills"),
    os.path.expanduser(os.path.join("~", ".agents", "skills")),
    os.path.expanduser(os.path.join("~", ".claude", "skills")),
    os.path.expanduser(os.path.join("~", ".cursor", "skills")),
    os.path.expanduser(os.path.join("~", ".codex", "skills")),
)


def strip_ansi(text):
    return ANSI_RE.sub("", text)


def parse_installs(text):
    text = text.replace(",", "").strip().upper()
    mult = 1
    if text.endswith("K"):
        mult, text = 1_000, text[:-1]
    elif text.endswith("M"):
        mult, text = 1_000_000, text[:-1]
    elif text.endswith("B"):
        mult, text = 1_000_000_000, text[:-1]
    try:
        return int(float(text) * mult)
    except ValueError:
        return 0


def parse_find_output(output):
    """Parse `npx skills find` output into deduplicated candidate dicts, ranked."""
    by_id = {}
    lines = strip_ansi(output).splitlines()
    for i, line in enumerate(lines):
        m = CANDIDATE_RE.match(line.strip())
        if not m:
            continue
        url = None
        for nxt in lines[i + 1 : i + 3]:
            um = URL_RE.search(nxt)
            if um:
                url = um.group(0).rstrip(".,);]")
                break
        cand_id = m.group("id")
        owner_repo, _, skill = cand_id.partition("@")
        installs = parse_installs(m.group("installs"))
        existing = by_id.get(cand_id)
        if existing is None or installs > existing["installs"]:
            by_id[cand_id] = {
                "id": cand_id,
                "owner_repo": owner_repo,
                "skill": skill,
                "source": "skills.sh",
                "installs": installs,
                "stars": None,
                "audit_required": True,
                "url": url or (existing["url"] if existing else None),
                "install_command": f"npx skills add {cand_id}",
            }
    candidates = list(by_id.values())
    candidates.sort(key=lambda c: (-c["installs"], c["id"].lower()))
    return candidates


def list_installed_skills(extra_dirs=None):
    """Discover already-installed local skills so audition never re-acquires them."""
    dirs = list(DEFAULT_SKILL_DIRS) + list(extra_dirs or [])
    seen = set()
    found = []
    for base in dirs:
        if not base or not os.path.isdir(base):
            continue
        try:
            entries = sorted(os.listdir(base))
        except OSError:
            continue
        for entry in entries:
            skill_dir = os.path.join(base, entry)
            skill_md = os.path.join(skill_dir, "SKILL.md")
            if not os.path.isfile(skill_md):
                continue
            real = os.path.realpath(skill_dir)
            if real in seen:
                continue
            seen.add(real)
            name, desc = _parse_frontmatter(skill_md, fallback_name=entry)
            found.append(
                {
                    "name": name,
                    "description": desc,
                    "path": skill_dir,
                }
            )
    return found


def _parse_frontmatter(skill_md_path, fallback_name):
    name = fallback_name
    desc = ""
    try:
        with open(skill_md_path, encoding="utf-8", errors="replace") as f:
            text = f.read(4096)
    except OSError:
        return name, desc
    if not text.startswith("---"):
        return name, desc
    parts = text.split("---", 2)
    if len(parts) < 3:
        return name, desc
    for line in parts[1].splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip().lower()
        val = val.strip().strip('"').strip("'")
        if key == "name" and val:
            name = val
        elif key == "description" and val:
            desc = val
    return name, desc


def search(query, timeout=90):
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError(
            "npx not found in PATH. Install Node.js (https://nodejs.org) to search skills.sh."
        )
    try:
        proc = subprocess.run(
            [npx, "-y", "skills@latest", "find", query],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"skills.sh search timed out after {timeout}s") from exc
    return parse_find_output((proc.stdout or "") + "\n" + (proc.stderr or ""))


# ---------------------------------------------------------------- GitHub

def _github_get(path, params, token=None, opener=None, timeout=30):
    """GET a GitHub API endpoint and return parsed JSON.

    The token (if any) goes in the Authorization header only; it is never
    printed, logged, or stored.
    """
    url = f"{GITHUB_API}{path}?{urllib.parse.urlencode(params)}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "audition-search-skills",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            raise GitHubSearchError(
                "GitHub search rate limit hit"
                + ("" if token else " (set GITHUB_TOKEN to raise the limit)")
            ) from exc
        if exc.code == 401:
            raise GitHubSearchError(
                "GitHub rejected the credentials (check GITHUB_TOKEN)"
            ) from exc
        raise GitHubSearchError(f"GitHub search failed: HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise GitHubSearchError(f"GitHub search failed: {exc}") from exc


def _recency_score(pushed_at, now=None):
    """1.0 for a push today, decaying with a ~180-day half-life."""
    if not pushed_at:
        return 0.0
    try:
        pushed = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
    except ValueError:
        return 0.0
    now = now or datetime.now(timezone.utc)
    age_days = max(0.0, (now - pushed).total_seconds() / 86400)
    return 0.5 ** (age_days / 180)


def _github_rank(item, has_skill_md=False, now=None):
    """Rank score: skill signals first, then stars, then recency."""
    topics = item.get("topics") or []
    score = 0.0
    if has_skill_md:
        score += 6.0  # a confirmed SKILL.md is the strongest signal
    if any(t in SKILL_TOPICS for t in topics):
        score += 3.0
    name_desc = f"{item.get('name', '')} {item.get('description') or ''}".lower()
    if "skill" in name_desc:
        score += 1.0
    score += math.log10(1 + (item.get("stargazers_count") or 0))
    score += _recency_score(item.get("pushed_at"), now=now)
    return score


def _repo_to_candidate(item, has_skill_md=False):
    owner_repo = item["full_name"]
    return {
        "id": owner_repo,
        "owner_repo": owner_repo,
        "skill": None,
        "source": "github",
        "installs": None,
        "stars": item.get("stargazers_count") or 0,
        "pushed_at": item.get("pushed_at"),
        "topics": item.get("topics") or [],
        "description": item.get("description"),
        "has_skill_md": bool(has_skill_md),
        "url": item.get("html_url"),
        "install_command": f"npx skills add {owner_repo}",
        "audit_required": True,
    }


def search_github(query, limit=10, token=None, opener=None, now=None):
    """Search GitHub for skill repositories matching `query`.

    Repository search is the default and needs no auth. With a token,
    code search additionally finds repos that contain a SKILL.md and
    marks them `has_skill_md` (code search requires authentication).
    Forks and archived repos are filtered out. Results are ranked by
    skill signals (SKILL.md, skill topics), stars, and pushed_at
    recency. Raises GitHubSearchError on rate limits or API failures.
    """
    if token is None:
        token = os.environ.get("GITHUB_TOKEN") or None
    # GitHub repo search does not support OR across topic qualifiers
    # (verified live: it returns zero results), so run two searches and
    # merge: topic-tagged skill repos, plus a plain "<query> skill"
    # search that catches repos without topics. Ranking then boosts
    # SKILL_TOPICS matches over plain matches.
    items = {}
    for q in (f"{query} topic:agent-skills", f"{query} skill"):
        data = _github_get(
            "/search/repositories",
            {
                "q": q,
                "sort": "stars",
                "order": "desc",
                "per_page": min(100, max(limit * 3, 30)),
            },
            token=token,
            opener=opener,
        )
        for item in data.get("items", []):
            if item.get("fork") or item.get("archived"):
                continue
            items.setdefault(item["full_name"].lower(), (item, False))

    if token:
        # Code search needs auth; use it to confirm real SKILL.md files.
        try:
            code = _github_get(
                "/search/code",
                {"q": f"{query} filename:SKILL.md", "per_page": 30},
                token=token,
                opener=opener,
            )
        except GitHubSearchError:
            code = {"items": []}  # repo results still stand on their own
        for hit in code.get("items", []):
            repo = hit.get("repository") or {}
            if not repo.get("full_name") or repo.get("fork") or repo.get("archived"):
                continue
            key = repo["full_name"].lower()
            if key in items:
                items[key] = (items[key][0], True)
            else:
                items[key] = (repo, True)

    ranked = sorted(
        items.values(),
        key=lambda pair: _github_rank(pair[0], pair[1], now=now),
        reverse=True,
    )
    return [_repo_to_candidate(item, has) for item, has in ranked[:limit]]


# ---------------------------------------------------------------- merging

def merge_candidates(*groups):
    """Concatenate ranked groups, dropping repos an earlier group already has.

    Each group keeps its own ranking and metric (installs for skills.sh,
    stars for GitHub). Several skills from one repo in the same group are
    different candidates, so all of them stay.
    """
    seen = set()
    merged = []
    for group in groups:
        fresh = [c for c in group if c["owner_repo"].lower() not in seen]
        seen.update(c["owner_repo"].lower() for c in fresh)
        merged.extend(fresh)
    return merged


def collect(query, source="skills.sh", limit=10, skills_search=search,
            github_search=search_github):
    """Run the requested source(s) and return merged candidates.

    Default `skills.sh` falls back to GitHub automatically when fewer
    than LOW_RESULTS candidates come back; a GitHub failure during
    fallback/`all` degrades to the skills.sh results with a warning on
    stderr, while an explicit `--source github` failure propagates.
    """
    if source == "github":
        return github_search(query, limit)
    primary = skills_search(query)
    if source == "skills.sh" and len(primary) >= LOW_RESULTS:
        return primary
    try:
        github = github_search(query, limit)
    except GitHubSearchError as exc:
        print(f"warning: {exc}", file=sys.stderr)
        return primary
    return merge_candidates(primary, github)



def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query", nargs="*", help="capability keywords")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--limit", type=int, default=10, help="max candidates to return")
    ap.add_argument(
        "--min-installs", type=int, default=0, help="filter out skills below N installs"
    )
    ap.add_argument(
        "--installed",
        action="store_true",
        help="list locally installed skills instead of searching remote registries",
    )
    ap.add_argument(
        "--parse-file", help="parse saved `npx skills find` output instead of searching"
    )
    ap.add_argument("--store", default=memory.DEFAULT_STORE, help="path to memory JSON file")
    ap.add_argument("--timeout", type=int, default=90, help="search timeout in seconds")
    ap.add_argument(
        "--source",
        choices=["skills.sh", "github", "all"],
        default="skills.sh",
        help="candidate source (default skills.sh, with automatic GitHub "
        "fallback when results are low)",
    )
    args = ap.parse_args(argv)

    if args.installed:
        installed = list_installed_skills()
        if args.json:
            print(json.dumps(installed, indent=2))
        else:
            if not installed:
                print("No locally installed skills found.")
            for item in installed:
                print(f"- {item['name']}  ({item['path']})")
                if item["description"]:
                    print(f"    {item['description'][:120]}")
        return 0

    query_str = " ".join(args.query).strip()
    try:
        if args.parse_file:
            with open(args.parse_file, encoding="utf-8", errors="replace") as f:
                candidates = parse_find_output(f.read())
        elif query_str:
            candidates = collect(
                query_str,
                source=args.source,
                limit=args.limit,
                skills_search=lambda q: search(q, timeout=args.timeout),
            )
        else:
            ap.error("provide a query, --installed, or --parse-file")
    except (OSError, RuntimeError, GitHubSearchError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc), "candidates": []}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.min_installs > 0:
        candidates = [
            c for c in candidates
            if c.get("installs") is None or c["installs"] >= args.min_installs
        ]
    candidates = candidates[: args.limit]
    failed = {
        d.get("skill", "").strip().lower(): d.get("reason", "")
        for d in memory.load_memory(args.store).get("disqualified", [])
    }
    for c in candidates:
        c["disqualified"] = failed.get(c["id"].lower())

    if args.json:
        print(json.dumps(candidates, indent=2))
    else:
        if not candidates:
            print("No matching skills found.")
        for rank, c in enumerate(candidates, 1):
            if c.get("source") == "github":
                metric = f"{c['stars']:,} stars, via github"
                if c.get("has_skill_md"):
                    metric += ", SKILL.md confirmed"
            else:
                metric = f"{c['installs']:,} installs, via skills.sh"
            print(f"{rank}. {c['id']}  ({metric})")
            if c["disqualified"] is not None:
                print(f"   SKIP, failed here before: {c['disqualified']}")
            print(f"   audit first: audition.py fetch {c['id']}")
            print(f"   install: {c['install_command']}")
            if c["url"]:
                print(f"   {c['url']}")
    return 0 if candidates else 1


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
