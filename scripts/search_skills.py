#!/usr/bin/env python3
"""Search skill registries for candidates and rank them by adoption.

Wraps the skills.sh CLI (`npx skills find <query>`) and parses its output
into structured candidates. Ranking: installs descending (adoption is the
strongest public quality signal), which is the order the audition loop
tries candidates in.

Usage:
    python3 search_skills.py "cad step stl"
    python3 search_skills.py "cad step stl" --json --limit 5
    python3 search_skills.py --parse-file find-output.txt   # offline/tests
"""
import argparse
import json
import re
import subprocess
import sys

# Lines look like:  earthtojake/text-to-cad@cad 16.8K installs
CANDIDATE_RE = re.compile(
    r"^(?P<id>[\w.\-]+/[\w.\-]+@[\w.\-]+)\s+(?P<installs>[\d.,]+[KM]?)\s+installs\s*$"
)
URL_RE = re.compile(r"https?://\S+")


def parse_installs(text):
    text = text.replace(",", "").strip().upper()
    mult = 1
    if text.endswith("K"):
        mult, text = 1_000, text[:-1]
    elif text.endswith("M"):
        mult, text = 1_000_000, text[:-1]
    try:
        return int(float(text) * mult)
    except ValueError:
        return 0


def parse_find_output(output):
    """Parse `npx skills find` output into candidate dicts, ranked."""
    candidates = []
    lines = output.splitlines()
    for i, line in enumerate(lines):
        m = CANDIDATE_RE.match(line.strip())
        if not m:
            continue
        url = None
        for nxt in lines[i + 1 : i + 3]:
            um = URL_RE.search(nxt)
            if um:
                url = um.group(0)
                break
        owner_repo, _, skill = m.group("id").partition("@")
        candidates.append(
            {
                "id": m.group("id"),
                "owner_repo": owner_repo,
                "skill": skill,
                "installs": parse_installs(m.group("installs")),
                "url": url,
                "install_command": f"npx skills add {m.group('id')}",
            }
        )
    candidates.sort(key=lambda c: c["installs"], reverse=True)
    return candidates


def search(query, timeout=90):
    proc = subprocess.run(
        ["npx", "-y", "skills@latest", "find", query],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return parse_find_output(proc.stdout + proc.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query", nargs="?", help="capability keywords")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--parse-file", help="parse saved find output instead of searching")
    args = ap.parse_args(argv)

    if args.parse_file:
        with open(args.parse_file, encoding="utf-8", errors="replace") as f:
            candidates = parse_find_output(f.read())
    elif args.query:
        candidates = search(args.query)
    else:
        ap.error("give a query or --parse-file")
    candidates = candidates[: args.limit]

    if args.json:
        print(json.dumps(candidates, indent=2))
    else:
        for rank, c in enumerate(candidates, 1):
            print(f"{rank}. {c['id']}  ({c['installs']:,} installs)")
            print(f"   install: {c['install_command']}")
            if c["url"]:
                print(f"   {c['url']}")
    return 0 if candidates else 1


if __name__ == "__main__":
    sys.exit(main())
