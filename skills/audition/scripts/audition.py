#!/usr/bin/env python3
"""Unified CLI for audition — the meta-skill that acquires capabilities.

Commands:
    doctor      Check local readiness (Python, npx, ffmpeg, Pillow, installed skills, memory)
    check       Look up capability in memory, local installed skills, and disqualifications
    scout       Search, read, compare and scan candidates in one step; print a shortlist
    search      List raw search results from skills.sh and GitHub
    fetch       Download a candidate to read and audit, without installing it
    audit       Security-audit a candidate skill folder or SKILL.md
    rubric      Print what good looks like for one kind of output
    gate        Inspect an output artifact and compute deterministic rubric PASS/FAIL
    memory      Manage remembered capabilities and disqualified skills
    scorecard   Generate a shareable Markdown + SVG Audition Scorecard

Usage:
    python3 audition.py doctor
    python3 audition.py check "cad 3d print" --json
    python3 audition.py scout "cad step stl" "parametric cad model"
    python3 audition.py search "cad step stl" --json
    python3 audition.py fetch owner/repo@skill
    python3 audition.py audit path/to/skill --json
    python3 audition.py gate output.mp4 --score "hook=4,typography=5,..."
    python3 audition.py gate page.html --press ArrowRight --steps 5
"""
import argparse
import importlib.util
import json
import os
import platform
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import audit_skill
import fetch_skill
import memory
import quality_gate
import scorecard
import scout
import search_skills
import web_probe
from _console import use_utf8


def run_doctor(as_json=False, store_path=memory.DEFAULT_STORE):
    has_pillow = importlib.util.find_spec("PIL") is not None
    installed = search_skills.list_installed_skills()
    mem = memory.load_memory(store_path)
    report = {
        "python": platform.python_version(),
        "os": platform.system(),
        "tools": {
            "npx": bool(shutil.which("npx")),
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "ffprobe": bool(shutil.which("ffprobe")),
            "pillow": has_pillow,
            "git": bool(shutil.which("git")),
            "browser": bool(web_probe.find_browser()),
        },
        "installed_skills_count": len(installed),
        "remembered_capabilities_count": len(mem.get("entries", [])),
        "disqualified_skills_count": len(mem.get("disqualified", [])),
        "ready": True,
    }
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Audition Doctor — Python {report['python']} ({report['os']})")
        for tool, ok in report["tools"].items():
            mark = "OK" if ok else "missing (optional)" if tool != "npx" else "missing (needed only to install skills)"
            print(f"  - {tool:8s}: {mark}")
        print(f"  - local skills installed : {report['installed_skills_count']}")
        print(f"  - remembered capabilities: {report['remembered_capabilities_count']}")
        print(f"  - disqualified skills    : {report['disqualified_skills_count']}")
    return 0


def run_check(query, as_json=False, store_path=memory.DEFAULT_STORE):
    known = memory.recall(store_path)
    remembered = memory.lookup_capability(query, data=known)
    installed = search_skills.list_installed_skills()
    matching_installed = []
    for s in installed:
        ratio = memory.match_ratio(query, f"{s['name']} {s['description']}")
        if ratio >= memory.MATCH_FLOOR:
            matching_installed.append({**s, "match": round(ratio, 2)})
    matching_installed.sort(key=lambda s: -s["match"])
    disqualified = known["disqualified"]
    rejected_ids = {d.get("skill", "").strip().lower() for d in disqualified}
    # Partial matches are listed as hints; only a strong, current one is
    # reason enough not to search.
    skip_search = any(
        r["match"] >= memory.STRONG_MATCH
        and not r["stale"]
        and r["skill"].strip().lower() not in rejected_ids
        for r in remembered
    ) or any(s["match"] >= memory.STRONG_MATCH for s in matching_installed)

    result = {
        "query": query,
        "remembered": remembered,
        "matching_installed": matching_installed,
        "disqualified": disqualified,
        "skip_search": skip_search,
    }
    if as_json:
        print(json.dumps(result, indent=2))
        return 0
    print(f"skip_search: {'yes' if skip_search else 'no, scout for it'}")
    for r in remembered[:3]:
        notes = [f"match {r['match']:.0%}"]
        if r.get("quality_score") is not None:
            notes.append(f"scored {r['quality_score']}")
        if r["stale"]:
            notes.append("old, try it again")
        if r["skill"].strip().lower() in rejected_ids:
            notes.append("failed since")
        print(f"remembered: {r['skill']} for {r['capability']} ({', '.join(notes)})")
    for s in matching_installed[:3]:
        print(f"installed: {s['name']} (match {s['match']:.0%}) {s['path']}")
    if disqualified:
        print(f"{len(disqualified)} skill(s) that failed before will be left out")
    return 0


def run_rubric(kind):
    """Print the scoring rules and one rubric, not the whole reference file."""
    path = os.path.join(os.path.dirname(HERE), "references", "quality-bar.md")
    with open(path, encoding="utf-8") as f:
        parts = f.read().split("\n## ")[1:]
    sections = {title: body.strip() for title, _, body in (p.partition("\n") for p in parts)}
    kinds = [title for title in sections if title != "scoring"]
    if kind not in kinds:
        print(f"error: choose one of: {', '.join(kinds)}", file=sys.stderr)
        return 2
    print(f"{sections['scoring']}\n\n{kind}\n\n{sections[kind]}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="audition.py",
        description="Unified CLI for audition — learn how to learn.",
    )
    ap.add_argument(
        "command",
        choices=["doctor", "check", "scout", "search", "fetch", "audit", "rubric", "gate",
                 "memory", "scorecard"],
        help="subcommand to run",
    )
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    args = ap.parse_args(argv)

    cmd = args.command
    rest = args.rest
    if os.path.realpath(os.getcwd()).startswith(os.path.realpath(os.path.dirname(HERE))):
        print(
            "warning: running inside the skill's own folder, so memory and downloads "
            "will be stored here. Run it from the user's project folder instead.",
            file=sys.stderr,
        )

    if cmd == "doctor":
        p = argparse.ArgumentParser(prog="audition.py doctor")
        p.add_argument("--json", action="store_true")
        p.add_argument("--store", default=memory.DEFAULT_STORE)
        a = p.parse_args(rest)
        return run_doctor(as_json=a.json, store_path=a.store)

    if cmd == "check":
        p = argparse.ArgumentParser(prog="audition.py check")
        p.add_argument("query", nargs="+")
        p.add_argument("--json", action="store_true")
        p.add_argument("--store", default=memory.DEFAULT_STORE)
        a = p.parse_args(rest)
        return run_check(" ".join(a.query), as_json=a.json, store_path=a.store)

    if cmd == "rubric":
        p = argparse.ArgumentParser(prog="audition.py rubric")
        p.add_argument("kind", help="video, audio, 3d, web, slides or docs")
        return run_rubric(p.parse_args(rest).kind)

    dispatch = {
        "scout": scout.main,
        "search": search_skills.main,
        "fetch": fetch_skill.main,
        "audit": audit_skill.main,
        "gate": quality_gate.main,
        "memory": memory.main,
        "scorecard": scorecard.main,
    }
    return dispatch[cmd](rest)


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
