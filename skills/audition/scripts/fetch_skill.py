#!/usr/bin/env python3
"""Download a candidate skill for reading and auditing, without installing it.

Makes a shallow Git copy, drops its history, and prints where each SKILL.md
is. Nothing from the copy is executed: no hooks, submodules, LFS downloads,
or symlinks. The copy goes under `.audition/trial/` in the current project by
default, so it stays off the system drive and is easy to delete.

Usage:
    python3 fetch_skill.py owner/repo@skill
    python3 fetch_skill.py owner/repo --out D:/trial --json
    python3 fetch_skill.py --clean
"""
import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys

from _console import use_utf8

DEFAULT_OUT = os.path.join(".audition", "trial")
ID_RE = re.compile(r"^(?P<owner>[A-Za-z0-9][\w-]*)/(?P<repo>[\w.-]+?)(@(?P<skill>[\w.-]+))?$", re.ASCII)
MIN_FREE = 500 * 1024 * 1024


class FetchError(Exception):
    pass


def remove_tree(path):
    """Delete a folder, including the read-only files Git makes on Windows."""
    def retry(func, target, _exc):
        os.chmod(target, stat.S_IWRITE)
        func(target)
    if os.path.isdir(path):
        shutil.rmtree(path, onerror=retry)


def find_skills(root, name=None):
    """Folders holding a SKILL.md, preferring those that match `name`."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "node_modules"})
        if "SKILL.md" in files:
            found.append(folder)
    if name:
        named = [f for f in found if os.path.basename(f).lower() == name.lower()]
        if not named:
            line = re.compile(rf"^name:\s*[\"']?{re.escape(name)}[\"']?\s*$", re.I | re.M)
            for folder in found:
                with open(os.path.join(folder, "SKILL.md"), encoding="utf-8",
                          errors="replace") as f:
                    if line.search(f.read(4096)):
                        named.append(folder)
        return named
    return found


def fetch(skill_id, out=DEFAULT_OUT, timeout=120, url=None):
    match = ID_RE.match(skill_id)
    if not match or match["repo"] in {".", ".."}:
        raise FetchError(f"expected owner/repo or owner/repo@skill, got '{skill_id}'")
    git = shutil.which("git")
    if not git:
        raise FetchError("git not found in PATH")
    os.makedirs(out, exist_ok=True)
    free = shutil.disk_usage(out).free
    if free < MIN_FREE:
        raise FetchError(
            f"only {free / 1e6:.0f} MB free on the drive holding {os.path.abspath(out)}; "
            "use --out on another drive"
        )
    dest = os.path.join(out, f"{match['owner']}_{match['repo']}")
    remove_tree(dest)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
    try:
        proc = subprocess.run(
            [git, "clone", "--quiet", "--depth", "1", "--no-recurse-submodules",
             "-c", "core.symlinks=false", "--",
             url or f"https://github.com/{match['owner']}/{match['repo']}.git", dest],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired as exc:
        remove_tree(dest)
        raise FetchError(f"download took longer than {timeout}s") from exc
    if proc.returncode != 0:
        remove_tree(dest)
        raise FetchError("git: " + (proc.stderr.strip().splitlines() or ["clone failed"])[-1])
    remove_tree(os.path.join(dest, ".git"))
    skills = find_skills(dest, match["skill"])
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(dest) for f in fs)
    return {"id": skill_id, "path": dest, "skills": skills, "size_bytes": size}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("skill", nargs="?", help="owner/repo or owner/repo@skill")
    ap.add_argument("--out", default=DEFAULT_OUT, help="where to keep the copies")
    ap.add_argument("--timeout", type=int, default=120, help="download limit in seconds")
    ap.add_argument("--clean", action="store_true",
                    help="delete the default trial folder (never --out)")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)
    if args.clean:
        remove_tree(DEFAULT_OUT)
        print(json.dumps({"removed": DEFAULT_OUT}) if args.json else f"Removed {DEFAULT_OUT}")
        return 0
    if not args.skill:
        ap.error("name a skill (owner/repo@skill) or use --clean")
    try:
        result = fetch(args.skill, out=args.out, timeout=args.timeout)
    except (FetchError, OSError) as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Downloaded {result['id']} to {result['path']} "
              f"({result['size_bytes'] / 1e6:.1f} MB). Not installed, nothing was run.")
        for folder in result["skills"]:
            print(f"  audit next: audition.py audit \"{folder}\"")
        if not result["skills"]:
            print("  no matching SKILL.md found; look through the folder yourself")
    return 0 if result["skills"] else 1


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
