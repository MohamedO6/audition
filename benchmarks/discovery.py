#!/usr/bin/env python3
"""Compare skill discovery: `npx skills find` against `audition.py scout`.

Runs the same tasks through both, records time and output size, and writes a
shuffled judging sheet that does not say which tool found what. Grade each row
0 (does not do the job), 1 (partly) or 2 (does the job), then run `score`.
Results change as the registries change.

    python benchmarks/discovery.py run --out E:/bench
    python benchmarks/discovery.py score --out E:/bench
"""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "skills", "audition", "scripts", "audition.py")
sys.path.insert(0, os.path.dirname(CLI))
import scout  # noqa: E402
import search_skills  # noqa: E402

# The first phrasing goes to both tools. scout also gets the others, because
# searching with several phrasings is part of how it works.
TASKS = {
    "Record a polished terminal demo as a GIF": ["terminal demo gif", "record cli screencast vhs", "asciinema terminal recording"],
    "Design a printed circuit board in KiCad": ["pcb design kicad", "schematic circuit layout", "electronics hardware gerber"],
    "Lay out a printable restaurant menu": ["restaurant menu design", "print layout typography pdf", "menu flyer template"],
    "Animate an SVG logo for a website": ["svg logo animation", "animated svg css smil", "logo reveal motion web"],
    "Make an interactive map from a CSV of places": ["interactive map geojson", "leaflet mapbox data map", "geospatial visualization csv"],
    "Write and typeset a LaTeX research paper": ["latex research paper", "academic paper writing typeset", "arxiv manuscript latex"],
    "Build a pixel-art sprite sheet for a game": ["pixel art sprite", "sprite sheet game animation", "2d game assets generator"],
    "Turn a long article into an illustrated comic": ["comic strip generator", "illustrated story panels", "article to comic manga"],
    "Create a printable crossword or puzzle book": ["crossword puzzle generator", "printable puzzle book", "word search sudoku worksheet"],
    "Produce an architecture diagram from code": ["architecture diagram", "generate system diagram from codebase", "mermaid c4 diagram"],
    "Transcribe an interview and add subtitles": ["transcribe audio subtitles", "whisper transcription srt", "video captions burn in"],
    "Make a 3D product viewer for a web shop": ["3d product viewer web", "three.js gltf model viewer", "webgl product configurator"],
}


def run_find(query):
    started = time.monotonic()
    proc = subprocess.run([shutil.which("npx"), "-y", "skills@latest", "find", query],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=120)
    text = search_skills.strip_ansi(proc.stdout)
    # In the order the tool prints them.
    ids = re.findall(r"^\s*([\w.-]+/[\w.-]+@[\w.-]+)\s+[\d.,]+[KMB]?\s+installs?", text, re.M)
    return {"ids": list(dict.fromkeys(ids))[:3], "seconds": time.monotonic() - started,
            "chars": len(text)}


def run_scout(queries, out):
    started = time.monotonic()
    proc = subprocess.run([sys.executable, CLI, "scout", *queries, "--out", out],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    ids = re.findall(r"^\d+\. (\S+) \|", proc.stdout, re.M)
    return {"ids": ids, "seconds": time.monotonic() - started, "chars": len(proc.stdout)}


def describe(skill_id):
    owner_repo, _, slug = skill_id.partition("@")
    files = scout.download({"owner_repo": owner_repo, "skill": slug or None,
                            "source": "skills.sh" if slug else "github"})
    if not files:
        return "(could not be downloaded)"
    _, description, body = scout.frontmatter(files["SKILL.md"])
    return scout.one_line(description, 420) + " || " + scout.one_line(body, 260)


def run(out):
    os.makedirs(out, exist_ok=True)
    results = {}
    for task, queries in TASKS.items():  # one at a time, so the timings are fair
        results[task] = {"find": run_find(queries[0]),
                         "scout": run_scout(queries, os.path.join(out, "trial"))}
        print(task, {k: round(v["seconds"], 1) for k, v in results[task].items()}, flush=True)
    rows = [(t, i) for t, r in results.items() for i in sorted({*r["find"]["ids"], *r["scout"]["ids"]})]
    with ThreadPoolExecutor(6) as pool:
        texts = list(pool.map(lambda row: describe(row[1]), rows))
    sheet = [{"task": t, "id": i, "text": x, "grade": None} for (t, i), x in zip(rows, texts)]
    order = list(TASKS)
    random.Random(7).shuffle(sheet)
    sheet.sort(key=lambda row: order.index(row["task"]))
    for name, data in (("results.json", results), ("sheet.json", sheet)):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)


def score(out):
    with open(os.path.join(out, "results.json"), encoding="utf-8") as f:
        results = json.load(f)
    with open(os.path.join(out, "sheet.json"), encoding="utf-8") as f:
        grades = {(r["task"], r["id"]): r["grade"] for r in json.load(f)}
    for tool in ("find", "scout"):
        runs = [(t, r[tool]) for t, r in results.items()]
        graded = [[grades[t, i] for i in r["ids"]] for t, r in runs]
        flat = [g for row in graded for g in row]
        seconds = sorted(r["seconds"] for _, r in runs)
        print(f"{tool:6} does the job: {sum(g == 2 for g in flat)}/{3 * len(runs)} of the top 3 | "
              f"first pick: {sum(bool(row) and row[0] == 2 for row in graded)}/{len(runs)} | "
              f"tasks with at least one: {sum(2 in row for row in graded)}/{len(runs)} | "
              f"median {seconds[len(seconds) // 2]:.1f}s | "
              f"about {sum(r['chars'] for _, r in runs) // len(runs) // 4} tokens printed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["run", "score"])
    ap.add_argument("--out", required=True, help="working folder for results")
    args = ap.parse_args()
    (run if args.step == "run" else score)(args.out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
