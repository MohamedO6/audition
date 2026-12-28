#!/usr/bin/env python3
"""Find the best skills for a job in one step, and print only a shortlist.

Popularity and a one-line description say little about whether a skill fits,
so this reads the skills themselves. It searches skills.sh and GitHub with
several phrasings at once, downloads the promising ones, reads every SKILL.md
in full, drops copies, scans the finalists for dangerous patterns, and notes
what they need that this machine lacks. The reading happens here rather than
in the model's context: the model sees a few lines per finalist.

Nothing is installed or run. Finalists are saved under `.audition/trial/`.

Usage:
    python3 scout.py "3d printable cad step stl" "parametric cad openscad"
    python3 scout.py "motion graphics video" "remotion animation" --top 5 --json
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import audit_skill
import memory
import search_skills
from _console import use_utf8
from fetch_skill import DEFAULT_OUT, ID_RE, MIN_FREE, remove_tree

SKILLS_SH = "https://skills.sh"
RAW_GITHUB = "https://raw.githubusercontent.com"
MAX_BYTES = 6 * 1024 * 1024  # per download
MAX_QUERIES = 4
LESSER_KNOWN = 1000  # installs below this count as lesser known
WORKERS = 8
# Fit leads. Popularity breaks near-ties; it does not outvote a better fit.
FIT_WEIGHT, RANK_WEIGHT, ADOPTION_WEIGHT = 0.65, 0.23, 0.12

CONSTANT_RE = re.compile(r"\b[A-Z][A-Z0-9_]{6,}\b")
KEY_ENDINGS = ("_API_KEY", "_API_TOKEN", "_ACCESS_TOKEN", "_SECRET_KEY", "_AUTH_TOKEN")
MCP_RE = re.compile(r"\bmcp__([a-z0-9-]+)__", re.I)
# Names used in examples rather than real requirements.
KEY_PLACEHOLDERS = re.compile(r"^(YOUR|MY|SOME|EXAMPLE|TEST|FAKE|DUMMY)_")
TOOLS = (
    "blender", "cargo", "chromium", "docker", "dotnet", "ffmpeg", "fluidsynth",
    "freecad", "gh", "go", "inkscape", "java", "kicad-cli", "latexmk", "magick",
    "node", "npx", "openscad", "pandoc", "pdflatex", "ruby", "soffice", "sox", "uv",
)
TOOL_LINE_RE = re.compile(
    r"^\s*(?:\$\s+)?(?:sudo\s+)?(" + "|".join(map(re.escape, TOOLS)) + r")\s+\S", re.M)
FENCE_RE = re.compile(r"^\s*```[^\n]*\n(.*?)^\s*```", re.M | re.S)
MAC_ONLY_RE = re.compile(r"\b(?:mac\s?os|darwin)[ -]only\b|\bonly (?:works |runs )?on macos\b", re.I)


# ---------------------------------------------------------------- network

def get(url, timeout=12):
    """GET `url` and return its bytes, or None on any failure."""
    request = urllib.request.Request(url, headers={"User-Agent": "audition-skill"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return data if len(data) <= MAX_BYTES else None


def get_json(url, timeout=12):
    data = get(url, timeout)
    try:
        return json.loads(data) if data else None
    except ValueError:
        return None


def search_registry(query, limit=30):
    """skills.sh results in registry order, or None when it cannot be reached."""
    params = urllib.parse.urlencode({"q": query, "limit": limit})
    reply = get_json(f"{SKILLS_SH}/api/search?{params}")
    if not isinstance(reply, dict) or not isinstance(reply.get("skills"), list):
        return None
    found = []
    for item in reply["skills"]:
        source, slug = str(item.get("source") or ""), str(item.get("skillId") or "")
        skill_id = f"{source}@{slug}"
        if not slug or not ID_RE.match(skill_id):
            continue
        found.append({
            "id": skill_id, "owner_repo": source, "skill": slug, "source": "skills.sh",
            "installs": int(item.get("installs") or 0), "stars": None,
            "copy": bool(item.get("isDuplicate")),
        })
    return found


def search_repos(query, limit=6):
    try:
        found = search_skills.search_github(query, limit)
    except search_skills.GitHubSearchError:
        return None
    return [{**c, "copy": False} for c in found if ID_RE.match(c["id"])]


def download(candidate):
    """The candidate's files as {path: text}. GitHub-only repos give SKILL.md alone."""
    owner_repo, slug = candidate["owner_repo"], candidate["skill"]
    if candidate["source"] == "github":
        data = get(f"{RAW_GITHUB}/{owner_repo}/HEAD/SKILL.md")
        return {"SKILL.md": data.decode("utf-8", "replace")} if data else None
    reply = get_json(f"{SKILLS_SH}/api/download/{owner_repo}/{urllib.parse.quote(slug)}")
    files = {}
    for item in (reply or {}).get("files") or []:
        path, text = item.get("path"), item.get("contents")
        if isinstance(path, str) and isinstance(text, str):
            files[path] = text
    return files if "SKILL.md" in files else None


# ---------------------------------------------------------------- reading

def frontmatter(text):
    """(name, description, body), including folded and block descriptions."""
    match = re.match(r"\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.S)
    if not match:
        return "", "", text
    fields, key = {}, None
    for line in match[1].splitlines():
        top = re.match(r"([A-Za-z_-]+):\s*(.*)$", line)
        if top:
            key = top[1].lower()
            fields[key] = "" if re.fullmatch(r"[>|][+-]?\d*", top[2].strip()) else top[2].strip()
        elif key and line.strip():
            fields[key] = f"{fields[key]} {line.strip()}".strip()
    clean = {k: v.strip("\"'") for k, v in fields.items()}
    return clean.get("name", ""), clean.get("description", ""), text[match.end():]


def one_line(text, limit):
    """Third-party text made safe to print: one line, no control characters."""
    text = audit_skill.INVISIBLE_RE.sub("", text)
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def needs(files):
    """What the skill mentions that may be missing here (names only, never values)."""
    skill_md = files["SKILL.md"]
    keys = Counter(k for text in files.values() for k in CONSTANT_RE.findall(text)
                   if k.endswith(KEY_ENDINGS) and not KEY_PLACEHOLDERS.match(k))
    missing = [k for k, _ in keys.most_common(3) if not os.environ.get(k)]
    commands = {t for block in FENCE_RE.findall(skill_md) for t in TOOL_LINE_RE.findall(block)}
    missing += sorted(t for t in commands if not shutil.which(t))[:3]
    missing += [f"{name} MCP server" for name in sorted(set(MCP_RE.findall(skill_md)))[:2]]
    if sys.platform != "darwin" and MAC_ONLY_RE.search(skill_md):
        missing.append("macOS")
    return missing


# ---------------------------------------------------------------- ranking

def fuse(lists):
    """Reciprocal rank fusion: high when several phrasings rank a skill high."""
    score = Counter()
    for found in lists:
        for rank, c in enumerate(found):
            score[c["id"].lower()] += 1 / (10 + rank)
    top = max(score.values(), default=1)
    return {k: v / top for k, v in score.items()}


def adoption(c):
    """0-1 on a log scale. Stars and installs are only compared within a source."""
    count = c["installs"] if c["source"] == "skills.sh" else c["stars"]
    return min(1.0, math.log10(1 + (count or 0)) / (6 if c["source"] == "skills.sh" else 5))


def pick_to_read(candidates, fused, count):
    """Mostly the strongest results, with places kept for lesser-known skills."""
    ranked = sorted(candidates, key=lambda c: -(fused[c["id"].lower()] + 0.5 * adoption(c)))
    known = [c for c in ranked if not is_lesser_known(c)]
    rare = [c for c in ranked if is_lesser_known(c)]
    kept = max(count - len(rare), count * 2 // 3)
    return known[:kept] + rare[: count - len(known[:kept])]


def is_lesser_known(c):
    return c["source"] == "github" or c["installs"] < LESSER_KNOWN


def fit(queries, c):
    """0-1: how much of the request the skill's own text covers.

    The name and description say what a skill is for; the body shows whether
    it really covers the details, but a long body mentions almost everything.
    """
    title = f"{c['skill'] or c['id']} {c['name']}".replace("-", " ").replace("_", " ")
    head = f"{title} {c['description']}"
    scores = [0.25 * memory.match_ratio(q, title) + 0.45 * memory.match_ratio(q, head)
              + 0.30 * memory.match_ratio(q, f"{head} {c['body']}") for q in queries]
    return 0.6 * max(scores) + 0.4 * sum(scores) / len(scores)


# ---------------------------------------------------------------- the search

def save(files, folder):
    """Write a download inside `folder`, refusing paths that would leave it."""
    remove_tree(folder)
    root = os.path.realpath(folder)
    for path, text in files.items():
        path = path.replace("\\", "/")
        target = os.path.realpath(os.path.join(root, path))
        if os.path.isabs(path) or ":" in path or not target.startswith(root + os.sep):
            continue
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        except OSError:
            continue


def scout(queries, top=3, read=16, out=DEFAULT_OUT, store=memory.DEFAULT_STORE,
          github=True, registry=search_registry, repos=search_repos, downloader=download):
    started = time.monotonic()
    queries = [q.strip() for q in queries if q.strip()][:MAX_QUERIES]
    notes = []
    with ThreadPoolExecutor(WORKERS) as pool:
        repo_job = pool.submit(repos, queries[0]) if github else None
        lists = list(pool.map(registry, queries))
        from_github = repo_job.result() if repo_job else []
        if all(found is None for found in lists):
            notes.append("skills.sh could not be reached")
        if from_github is None:
            notes.append("GitHub search was unavailable (rate limit or network)")
        lists = [found for found in lists if found]
        listed = {c["owner_repo"].lower() for found in lists for c in found}
        extra = [c for c in from_github or [] if c["owner_repo"].lower() not in listed]
        fused = fuse(lists + [extra])
        unique = {c["id"].lower(): c for found in lists + [extra] for c in found}

        failed = {d.get("skill", "").strip().lower()
                  for d in memory.recall(store)["disqualified"]}
        originals = {c["skill"] for c in unique.values() if not c["copy"]}
        pool_of = [c for key, c in unique.items()
                   if key not in failed and not (c["copy"] and c["skill"] in originals)]
        chosen = pick_to_read(pool_of, fused, read)
        texts = list(pool.map(downloader, chosen))

    ready, bodies = [], set()
    for c, files in sorted(zip(chosen, texts), key=lambda p: -adoption(p[0])):
        if not files:
            continue
        name, description, body = frontmatter(files["SKILL.md"])
        digest = hashlib.sha256(" ".join(body.split()).encode("utf-8", "replace")).hexdigest()
        if digest in bodies:  # the same skill republished under another name
            continue
        bodies.add(digest)
        ready.append({**c, "files": files, "name": name, "description": description,
                      "body": body, "needs": needs(files)})

    for c in ready:
        c["fit"] = fit(queries, c)
        c["score"] = (FIT_WEIGHT * c["fit"] + RANK_WEIGHT * fused[c["id"].lower()]
                      + ADOPTION_WEIGHT * adoption(c)
                      - 0.08 * bool(c["needs"]))
    ready.sort(key=lambda c: (-c["score"], c["id"]))

    finalists = ready[: top + 2]
    os.makedirs(out, exist_ok=True)
    if shutil.disk_usage(out).free < MIN_FREE:
        raise OSError(f"the drive holding {os.path.abspath(out)} is nearly full; use --out")
    for c in finalists:
        c["path"] = os.path.join(out, re.sub(r"[/@]", "_", c["id"]))
        save(c["files"], c["path"])
        report = audit_skill.audit(c["path"])
        c["scan"] = report["verdict"]
        c["flags"] = Counter(f["label"] for f in report["findings"]
                             if f["severity"] == ("reject" if c["scan"] == "REJECT" else "review"))
        if c["scan"] == "REJECT":  # sometimes a false alarm, so demoted, not hidden
            c["score"] -= 0.15
    finalists.sort(key=lambda c: (-c["score"], c["id"]))
    shortlist = finalists[:top]
    # Keep one place for a skill popularity alone would never surface.
    if top > 1 and not any(is_lesser_known(c) for c in shortlist):
        rare = [c for c in finalists[top:] if is_lesser_known(c) and c["scan"] != "REJECT"
                and c["fit"] >= shortlist[-1]["fit"]]
        if rare:
            shortlist[-1] = rare[0]
    for c in finalists:
        if c not in shortlist:
            remove_tree(c["path"])
    return {
        "found": len(unique), "read": len(ready), "seconds": round(time.monotonic() - started, 1),
        "notes": notes, "shortlist": [present(c) for c in shortlist],
    }


def present(c):
    return {
        "id": c["id"], "fit": round(100 * c["fit"]),
        "installs" if c["source"] == "skills.sh" else "stars":
            c["installs"] if c["source"] == "skills.sh" else c["stars"],
        "lesser_known": is_lesser_known(c),
        "about": one_line(c["description"], 150), "needs": c["needs"], "scan": c["scan"],
        "flags": dict(c["flags"].most_common(3)),
        "tokens": len(c["files"]["SKILL.md"]) // 4,
        "path": os.path.join(c["path"], "SKILL.md").replace(os.sep, "/"),
        "partial": c["source"] == "github",
    }


def short(count):
    for size, unit in ((1_000_000, "M"), (1_000, "K")):
        if count >= size:
            return f"{count / size:.1f}".rstrip("0").rstrip(".") + unit
    return str(count)


def render(result):
    lines = [f"Found {result['found']}, read {result['read']} in full, {result['seconds']}s. "
             "Nothing installed or run. The descriptions are the authors' claims."]
    lines += [f"note: {n}" for n in result["notes"]]
    for i, c in enumerate(result["shortlist"], 1):
        count = f"{short(c['installs'])} installs" if "installs" in c else f"{short(c['stars'])} stars"
        rare = ", lesser known" if c["lesser_known"] else ""
        lines.append(f"{i}. {c['id']} | fit {c['fit']}% | {count}{rare} | scan {c['scan']} "
                     f"| {short(c['tokens'])} tokens")
        if c["about"]:
            lines.append(f"   {c['about']}")
        if c["needs"]:
            lines.append(f"   mentions, check you have: {', '.join(c['needs'])}")
        if c["flags"]:
            lines.append("   flags: " + ", ".join(f"{k} x{n}" for k, n in c["flags"].items()))
        lines.append(f"   {c['path']}" + (" (SKILL.md only; fetch the rest)" if c["partial"] else ""))
    if not result["shortlist"]:
        lines.append("No fitting skill found. Try other words, or do the job without one.")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="+", help=f"1-{MAX_QUERIES} phrasings, each in quotes")
    ap.add_argument("--top", type=int, default=3, help="finalists to print (default 3)")
    ap.add_argument("--read", type=int, default=16, help="skills to read in full (default 16)")
    ap.add_argument("--out", default=DEFAULT_OUT, help="where finalists are saved")
    ap.add_argument("--store", default=memory.DEFAULT_STORE, help="path to memory JSON file")
    ap.add_argument("--no-github", action="store_true", help="search skills.sh only")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)
    top = max(1, min(args.top, 10))
    try:
        result = scout(args.query, top=top, read=max(top, min(args.read, 40)), out=args.out,
                       store=args.store, github=not args.no_github)
    except OSError as exc:
        print(json.dumps({"error": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False) if args.json else render(result))
    return 0 if result["shortlist"] else 1


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
