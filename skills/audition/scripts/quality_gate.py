#!/usr/bin/env python3
"""Quality-gate inspector for audition outputs.

Generates the objective evidence the self-critique loop scores against:
  - video:    contact sheet of frames across the file, duration/resolution/fps
              probe, integrated loudness (LUFS), true peak, silence spans,
              mid-video black-frame spans
  - audio:    duration, loudness (LUFS), true peak, LRA, silence spans
  - image:    dimensions, format, file size
  - cad:      STEP (ISO-10303-21) or STL (binary/ASCII triangle count) validation
  - web:      screenshots at several real window sizes (and after each key press
              for decks), console errors, failed requests, sideways overflow
  - document: file size, container and truncation checks

Also evaluates rubric scores deterministically (--score):
  PASS = average >= 4.0 AND no dimension below 3 AND no blocker.
A blocker is an objective defect (empty, corrupt, or truncated file) that no
self-assigned score can override. Flags alone inform the scoring.

Usage:
    python3 quality_gate.py <file> [--out DIR] [--frames N] [--json]
    python3 quality_gate.py deck.html --press ArrowRight --steps 5
    python3 quality_gate.py <file> --score "hook=4,typography=5,motion=4,depth=4,pacing=4,sound=4,story=5,polish=4"
"""
import argparse
from fractions import Fraction
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile

import web_probe
from _console import use_utf8

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".gif"}
WEB_EXTS = {".html", ".htm"}
CAD_EXTS = {".stl", ".step", ".stp", ".obj", ".3mf"}

TEMPLATES = {
    "video": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   File: {path}
Scores 0-5: hook __  typography __  motion __  depth __
            pacing __  sound __  story __  polish __   avg __  min __
Three weakest things (with timestamps):
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
    "audio": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   File: {path}
Scores 0-5: arrangement __  sound_design __  dynamics __  fit __   avg __  min __
Three weakest things (with timestamps):
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
    "image": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   File: {path}
Scores 0-5: presentation __  readability __  annotation __  accuracy __   avg __  min __
Three weakest things:
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
    "cad": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   File: {path}
Scores 0-5: presentation __  readability __  annotation __  geometry_truth __   avg __  min __
Three weakest things:
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
    "web": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   Page: {path}
Scores 0-5: hierarchy __  responsiveness __  interactivity __  language_access __   avg __  min __
Three weakest things (with window size and step):
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
    "document": """
--- CRITIQUE (fill honestly; PASS = avg >= 4.0 AND min >= 3) ---
Round: __   File: {path}
Scores 0-5: formatting __  accuracy __  visual_preview __  locale __   avg __  min __
Three weakest things:
1.
2.
3.
Fixes to apply this round:
Still short / honest shortfall:
Verdict: PASS / FAIL -> next round
----------------------------------------------------------------
""",
}


def parse_fps(rate_str):
    """Safely parse an ffprobe rational frame rate like '30000/1001' via Fraction."""
    if not rate_str:
        return 0.0
    try:
        frac = Fraction(str(rate_str))
        return float(frac)
    except (ValueError, ZeroDivisionError):
        return 0.0


def evaluate_scores(scores, blockers=()):
    """Deterministic verdict: avg >= 4.0, min >= 3.0, and no technical blocker."""
    if not scores:
        raise ValueError("No scores provided.")
    vals = []
    for k, v in scores.items():
        fv = float(v)
        if not (0.0 <= fv <= 5.0):
            raise ValueError(f"Score for '{k}' must be between 0 and 5 (got {v}).")
        vals.append(fv)
    avg = round(sum(vals) / len(vals), 2)
    mn = min(vals)
    passed = avg >= 4.0 and mn >= 3.0 and not blockers
    failing = [k for k, v in scores.items() if float(v) < 3.0]
    return {
        "scores": {k: float(v) for k, v in scores.items()},
        "avg": avg,
        "min": mn,
        "verdict": "PASS" if passed else "FAIL",
        "below_floor": failing,
        "blockers": list(blockers),
    }


def parse_score_arg(text):
    scores = {}
    for pair in text.split(","):
        pair = pair.strip()
        if not pair:
            continue
        if "=" not in pair:
            raise ValueError(f"Expected key=value in --score, got '{pair}'")
        k, _, v = pair.partition("=")
        scores[k.strip()] = float(v.strip())
    return scores


def run(cmd):
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


def probe(path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    r = run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            path,
        ]
    )
    if r.returncode != 0 or not r.stdout.strip():
        return {}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {}


def loudness(path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    r = run([ffmpeg, "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        return {
            "lufs": float(d["input_i"]),
            "true_peak_db": float(d["input_tp"]),
            "lra": float(d["input_lra"]),
        }
    except (json.JSONDecodeError, KeyError, ValueError):
        return None


def parse_spans(stderr_text, label, duration=None):
    """Pair start/end timestamps from ffmpeg detect filters, handling EOF spans."""
    events = []
    for line in stderr_text.splitlines():
        sm = re.search(rf"{label}_start:\s*([\d.]+)", line)
        if sm:
            events.append(("start", float(sm.group(1))))
        em = re.search(rf"{label}_end:\s*([\d.]+)", line)
        if em:
            events.append(("end", float(em.group(1))))
    result = []
    cur_start = None
    for kind, ts in events:
        if kind == "start":
            cur_start = ts
        elif kind == "end" and cur_start is not None:
            result.append((cur_start, ts))
            cur_start = None
    if cur_start is not None and duration is not None and duration > cur_start:
        result.append((cur_start, duration))
    return result


def spans(path, filt, label, duration=None):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return []
    r = run(
        [
            ffmpeg,
            "-i",
            path,
            "-af" if "silence" in filt else "-vf",
            filt,
            "-f",
            "null",
            "-",
        ]
    )
    return parse_spans(r.stderr, label, duration=duration)


def contact_sheet(path, out, duration, n):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None, "ffmpeg not installed; skipped contact sheet"
    os.makedirs(out, exist_ok=True)
    # Remove stale frames from previous rounds
    for old in os.listdir(out):
        if old.startswith("frame_") and old.endswith(".png"):
            try:
                os.remove(os.path.join(out, old))
            except OSError:
                pass
    fps = max(n / max(duration, 0.1), 0.05)
    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            "-i",
            path,
            "-vf",
            f"fps={fps:.4f},scale=480:-1",
            os.path.join(out, "frame_%03d.png"),
        ]
    )
    frames = sorted(
        f for f in os.listdir(out) if f.startswith("frame_") and f.endswith(".png")
    )
    if not frames:
        return None, "no frames extracted"
    try:
        from PIL import Image
    except ImportError:
        return (
            {"frames_dir": out, "count": len(frames), "sheet": None},
            "Pillow not installed; extracted individual frames without stitching contact sheet",
        )
    ims = [Image.open(os.path.join(out, f)) for f in frames]
    w, h = ims[0].size
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (16, 16, 16))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet_path = os.path.join(out, "contact_sheet.png")
    sheet.save(sheet_path)
    return {"sheet": sheet_path, "count": len(frames)}, None


def inspect_cad(path):
    ext = os.path.splitext(path)[1].lower()
    size = os.path.getsize(path)
    meta = {"format": ext.lstrip(".").upper(), "size_bytes": size}
    flags = []
    if size == 0:
        flags.append("empty CAD file")
        return meta, flags
    with open(path, "rb") as f:
        head = f.read(256)
    if ext in {".step", ".stp"}:
        if b"ISO-10303-21" not in head:
            flags.append("missing ISO-10303-21 STEP header")
        with open(path, "rb") as f:
            f.seek(max(0, size - 256))
            tail = f.read(256)
        if b"END-ISO-10303-21" not in tail:
            flags.append("missing END-ISO-10303-21 STEP footer (truncated?)")
        meta["valid_step_framing"] = not flags
    elif ext == ".stl":
        if head.lstrip().startswith(b"solid") and b"facet normal" in head:
            meta["stl_type"] = "ascii"
            with open(path, "rb") as f:
                f.seek(max(0, size - 256))
                if b"endsolid" not in f.read():
                    flags.append("missing endsolid ASCII STL footer (truncated?)")
        elif size >= 84:
            tri_count = struct.unpack("<I", head[80:84])[0]
            expected_size = 84 + tri_count * 50
            meta["stl_type"] = "binary"
            meta["triangles"] = tri_count
            meta["byte_exact"] = size == expected_size
            if tri_count == 0:
                flags.append("binary STL contains no triangles")
            if size != expected_size:
                flags.append(
                    f"binary STL size mismatch: got {size} bytes, expected {expected_size} for {tri_count} triangles"
                )
        else:
            flags.append("STL file too small to be valid (< 84 bytes)")
    elif ext == ".3mf":
        if not zipfile.is_zipfile(path):
            flags.append("not a valid 3MF (ZIP) container")
    elif ext == ".obj":
        with open(path, "rb") as f:
            kinds = {line.split(None, 1)[0] for line in f if line.strip()}
        if not {b"v", b"f"} <= kinds:
            flags.append("OBJ has no vertices or no faces")
    return meta, flags


def is_url(path):
    return path.lower().startswith(("http://", "https://"))


def detect_kind(path):
    if is_url(path):
        return "web"
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in VIDEO_EXTS:
        return "video"
    if ext in CAD_EXTS:
        return "cad"
    if ext in WEB_EXTS:
        return "web"
    return "document"


def web_sheet(shots, out):
    """Stitch screenshots into one image, a row per window size."""
    try:
        from PIL import Image
    except ImportError:
        return None
    rows = {}
    for shot in shots:
        rows.setdefault(shot["view"].split()[0], []).append(shot["path"])
    height = 360
    strips = []
    for paths in rows.values():
        ims = []
        for p in paths:
            with Image.open(p) as im:
                ims.append(im.convert("RGB").resize((im.width * height // im.height, height)))
        strips.append(ims)
    width = max(sum(im.width + 8 for im in ims) for ims in strips)
    sheet = Image.new("RGB", (width, len(strips) * (height + 8)), (200, 0, 80))
    for r, ims in enumerate(strips):
        x = 0
        for im in ims:
            sheet.paste(im, (x, r * (height + 8)))
            x += im.width + 8
    path = os.path.join(out, "web_sheet.png")
    sheet.save(path)
    return path


def inspect_web(path, report, out, press, steps, settle):
    if not out:
        base = "page" if is_url(path) else os.path.splitext(path)[0]
        out = base + "_gate"
    try:
        found = web_probe.probe(path, out, press=press, steps=steps, settle=settle)
    except web_probe.WebProbeError as exc:
        report["warnings"].append(f"page NOT inspected: {exc}")
        return
    report["web"] = {"shots": found["shots"], "sheet": web_sheet(found["shots"], out)}
    report["flags"].extend(found["problems"])
    report["flags"].extend(f"sideways overflow at {o}" for o in found["overflow"])
    if not press:
        report["warnings"].append(
            "only the first view was photographed; for slides or steps add "
            "--press ArrowRight --steps N"
        )


def inspect_file(path, out=None, frames=16, press=None, steps=0, settle=2.5):
    if is_url(path):
        report = {"file": path, "kind": "web", "size_bytes": None,
                  "flags": [], "blockers": [], "warnings": []}
        inspect_web(path, report, out, press, steps, settle)
        return report
    if not os.path.isfile(path):
        raise FileNotFoundError(f"File not found: {path}")

    kind = detect_kind(path)
    size_bytes = os.path.getsize(path)
    report = {
        "file": path,
        "kind": kind,
        "size_bytes": size_bytes,
        "flags": [],
        "blockers": [],
        "warnings": [],
    }

    def block(*problems):
        report["flags"].extend(problems)
        report["blockers"].extend(problems)

    if size_bytes == 0:
        block("empty file (0 bytes)")
        return report

    if kind == "cad":
        cad_meta, cad_flags = inspect_cad(path)
        report["cad"] = cad_meta
        block(*cad_flags)
        return report

    if kind == "image":
        try:
            from PIL import Image

            with Image.open(path) as im:
                im.load()  # decode fully so truncated files are caught
                report["image"] = {
                    "width": im.width,
                    "height": im.height,
                    "mode": im.mode,
                    "format": im.format,
                }
                if im.width < 800 or im.height < 600:
                    report["flags"].append(
                        f"low image resolution ({im.width}x{im.height})"
                    )
        except (OSError, SyntaxError, ValueError) as exc:
            block(f"image cannot be decoded: {exc}")
        except ImportError:
            info = probe(path)
            if info == {}:
                block("image cannot be decoded")
            elif info:
                vid = next(
                    (s for s in info.get("streams", []) if s.get("codec_type") == "video"),
                    None,
                )
                if vid:
                    report["image"] = {
                        "width": vid.get("width"),
                        "height": vid.get("height"),
                        "codec": vid.get("codec_name"),
                    }
            else:
                report["warnings"].append(
                    "neither Pillow nor ffprobe available for image dimension probe"
                )
        return report

    if kind == "web":
        inspect_web(path, report, out, press, steps, settle)
        return report

    if kind == "document":
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            with open(path, "rb") as f:
                if b"%PDF-" not in f.read(1024):
                    block("missing %PDF header")
                f.seek(max(0, size_bytes - 2048))
                if b"%%EOF" not in f.read():
                    block("missing %%EOF PDF footer (truncated?)")
        elif ext in {".docx", ".xlsx", ".pptx"} and not zipfile.is_zipfile(path):
            block(f"not a valid {ext[1:].upper()} (ZIP) container")
        return report

    # Video or audio
    info = probe(path)
    if info is None:
        report["warnings"].append(
            "ffprobe not installed; skipped media probe (install ffmpeg for full checks)"
        )
        return report

    streams = info.get("streams", [])
    fmt = info.get("format", {})
    dur = float(fmt.get("duration", 0) or 0)
    report["duration_s"] = round(dur, 2)
    vid = next((s for s in streams if s.get("codec_type") == "video"), None)
    aud = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if (vid if kind == "video" else aud) is None:
        block(f"no readable {kind} stream (corrupt or wrong format)")
        return report

    if vid and kind == "video":
        fps = parse_fps(vid.get("r_frame_rate", "0/1"))
        report["video"] = {
            "width": vid.get("width", 0),
            "height": vid.get("height", 0),
            "codec": vid.get("codec_name"),
            "fps": round(fps, 2),
        }
        if vid.get("width", 0) < 1280:
            report["flags"].append("resolution below 720p")
        out_dir = out or (os.path.splitext(path)[0] + "_gate")
        sheet_info, sheet_warn = contact_sheet(path, out_dir, dur, frames)
        if sheet_warn:
            report["warnings"].append(sheet_warn)
        if sheet_info:
            report["contact_sheet"] = sheet_info
        black = spans(path, "blackdetect=d=0.4:pix_th=0.10", "black", duration=dur)
        black = [(s, e) for s, e in black if not (s < 0.6 or e > dur - 0.6)]
        if black:
            report["flags"].append(f"black spans mid-video: {black}")

    if aud:
        loud = loudness(path)
        if loud:
            report["audio"] = loud
            if not (-16 <= loud["lufs"] <= -8):
                report["flags"].append(
                    f"loudness {loud['lufs']} LUFS outside -16..-8 LUFS"
                )
            if loud["true_peak_db"] > -0.5:
                report["flags"].append(
                    f"true peak {loud['true_peak_db']} dB above -0.5 dB (clipping risk)"
                )
        sil = [
            (s, e)
            for s, e in spans(
                path, "silencedetect=n=-45dB:d=0.5", "silence", duration=dur
            )
            if e - s > 0.5 and not (s < 0.6 or e > dur - 0.6)
        ]
        if sil:
            report["flags"].append(f"silence >0.5s mid-file: {sil}")
    elif vid and kind == "video" and os.path.splitext(path)[1].lower() != ".gif":
        report["flags"].append("NO AUDIO TRACK — sound dimension scores 1")

    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", nargs="?", help="artifact file to inspect")
    ap.add_argument("--out", default=None, help="directory for extracted contact sheet")
    ap.add_argument("--frames", type=int, default=16, help="contact sheet frame count")
    ap.add_argument("--press", choices=sorted(web_probe.KEYS),
                    help="web pages: key that moves to the next slide or step")
    ap.add_argument("--steps", type=int, default=1, help="web pages: how often to press it")
    ap.add_argument("--settle", type=float, default=2.5,
                    help="web pages: seconds to wait before each screenshot")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument(
        "--score",
        default=None,
        help="comma-separated dimension=score pairs (e.g. 'hook=4,typography=5,...') to compute PASS/FAIL",
    )
    args = ap.parse_args(argv)

    if not args.file and not args.score:
        ap.error("provide a file to inspect and/or --score")

    output = {}
    if args.file:
        try:
            output["inspection"] = inspect_file(
                args.file, out=args.out, frames=args.frames,
                press=args.press, steps=args.steps, settle=args.settle,
            )
        except FileNotFoundError as exc:
            if args.json:
                print(json.dumps({"error": str(exc)}, indent=2))
            else:
                print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.score:
        try:
            output["evaluation"] = evaluate_scores(
                parse_score_arg(args.score),
                blockers=output.get("inspection", {}).get("blockers", ()),
            )
            output["evaluation"]["artifact_checked"] = bool(args.file)
        except ValueError as exc:
            if args.json:
                print(json.dumps({"error": str(exc)}, indent=2))
            else:
                print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(output, indent=2))
    else:
        insp = output.get("inspection")
        if insp:
            print(
                f"file: {insp['file']}  kind: {insp['kind']}"
                + (f"  size: {insp['size_bytes'] / 1e6:.2f} MB" if insp["size_bytes"] else "")
            )
            if "duration_s" in insp:
                print(f"duration: {insp['duration_s']:.2f}s")
            if "video" in insp:
                v = insp["video"]
                print(
                    f"video: {v['width']}x{v['height']} {v['codec']} fps={v['fps']:.0f}"
                )
            if "image" in insp:
                im = insp["image"]
                print(
                    f"image: {im.get('width')}x{im.get('height')} "
                    f"{im.get('format') or im.get('codec', '')}"
                )
            if "cad" in insp:
                print(f"cad: {insp['cad']}")
            if "web" in insp:
                shots = insp["web"]["shots"]
                where = insp["web"]["sheet"] or os.path.dirname(shots[0]["path"])
                print(f"screenshots: {where} ({len(shots)} views) — LOOK AT THEM")
            if "contact_sheet" in insp:
                cs = insp["contact_sheet"]
                if cs.get("sheet"):
                    print(
                        f"contact sheet: {cs['sheet']} ({cs['count']} frames) — LOOK AT IT"
                    )
            if "audio" in insp:
                a = insp["audio"]
                print(
                    f"loudness: {a['lufs']} LUFS, true peak {a['true_peak_db']} dB, "
                    f"LRA {a['lra']}"
                )
            for w in insp["warnings"]:
                print(f"WARNING: {w}")
            print(
                "FLAGS:",
                "; ".join(insp["flags"])
                if insp["flags"]
                else "none (technical only — the rubric still decides)",
            )
            if not args.score:
                print(TEMPLATES[insp["kind"]].format(path=insp["file"]))

        ev = output.get("evaluation")
        if ev:
            if not ev["artifact_checked"]:
                print("WARNING: no file given; this verdict covers the scores only")
            print(
                f"RUBRIC VERDICT: {ev['verdict']}  (avg={ev['avg']}, min={ev['min']})"
            )
            if ev["below_floor"]:
                print(f"Dimensions below floor (<3): {', '.join(ev['below_floor'])}")
            if ev["blockers"]:
                print(f"Technical blockers: {'; '.join(ev['blockers'])}")

    if "evaluation" in output:
        return 0 if output["evaluation"]["verdict"] == "PASS" else 1
    return 0


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
