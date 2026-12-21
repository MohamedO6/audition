#!/usr/bin/env python3
"""Search skill registries for candidates, rank by adoption, and inspect local skills.

Wraps the skills.sh CLI (`npx skills find <query>`) and parses its output
into structured candidates ranked by install count (adoption is the strongest
public quality signal), which is the order the audition loop tries them in.

Usage:
    python3 search_skills.py "cad step stl"
    python3 search_skills.py "cad step stl" --json --limit 5
    python3 search_skills.py --installed --json
    python3 search_skills.py --parse-file find-output.txt   # offline/tests
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")

# Lines look like:  earthtojake/text-to-cad@cad 16.8K installs
CANDIDATE_RE = re.compile(
    r"^(?P<id>[\w.\-]+/[\w.\-]+@[\w.\-]+)\s+(?P<installs>[\d.,]+[KMB]?)\s+installs?\s*$",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+")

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
                "installs": installs,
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
    ap.add_argument("--timeout", type=int, default=90, help="search timeout in seconds")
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
            candidates = search(query_str, timeout=args.timeout)
        else:
            ap.error("provide a query, --installed, or --parse-file")
    except (OSError, RuntimeError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc), "candidates": []}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.min_installs > 0:
        candidates = [c for c in candidates if c["installs"] >= args.min_installs]
    candidates = candidates[: args.limit]

    if args.json:
        print(json.dumps(candidates, indent=2))
    else:
        if not candidates:
            print("No matching skills found.")
        for rank, c in enumerate(candidates, 1):
            print(f"{rank}. {c['id']}  ({c['installs']:,} installs)")
            print(f"   install: {c['install_command']}")
            if c["url"]:
                print(f"   {c['url']}")
    return 0 if candidates else 1


if __name__ == "__main__":
    sys.exit(main())
