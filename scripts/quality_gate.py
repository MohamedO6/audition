#!/usr/bin/env python3
"""Quality-gate inspector for audition outputs.

Generates the evidence the self-critique loop scores against:
  - video: contact sheet of frames across the whole file + full-res
    peak frames, duration/resolution/fps probe, loudness (LUFS),
    silence spans, black-frame spans
  - audio: duration, loudness, peak, silence spans
  - image: dimensions

Then prints a critique template (see references/quality-bar.md).
The agent must LOOK at the contact sheet, fill the scores honestly,
name the three weakest things, fix, and re-run. PASS = avg >= 4.0
and no dimension below 3. Never deliver v1.

Usage: python3 scripts/quality_gate.py <file> [--out DIR] [--frames N]
"""
import argparse, json, os, re, subprocess, sys

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
             "-of", "json", path])
    return json.loads(r.stdout) if r.returncode == 0 else {}

def loudness(path):
    r = run(["ffmpeg", "-i", path, "-af", "loudnorm=print_format=json",
             "-f", "null", "-"])
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    if not m:
        return None
    d = json.loads(m.group(0))
    return {"lufs": float(d["input_i"]), "true_peak_db": float(d["input_tp"]),
            "lra": float(d["input_lra"])}

def spans(path, filt, label):
    r = run(["ffmpeg", "-i", path, "-af" if "silence" in filt else "-vf",
             filt, "-f", "null", "-"])
    starts = re.findall(rf"{label}_start: ([\d.]+)", r.stderr)
    ends = re.findall(rf"{label}_end: ([\d.]+)", r.stderr)
    return list(zip([float(s) for s in starts], [float(e) for e in ends]))

def contact_sheet(path, out, duration, n):
    fps = max(n / max(duration, 0.1), 0.05)
    run(["ffmpeg", "-y", "-v", "error", "-i", path,
         "-vf", f"fps={fps:.4f},scale=480:-1", f"{out}/frame_%03d.png"])
    frames = sorted(f for f in os.listdir(out) if f.startswith("frame_"))
    if not frames:
        return None
    from PIL import Image
    ims = [Image.open(f"{out}/{f}") for f in frames]
    w, h = ims[0].size
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h), (16, 16, 16))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(f"{out}/contact_sheet.png")
    return f"{out}/contact_sheet.png", len(frames)

TEMPLATE = """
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
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--out", default=None)
    ap.add_argument("--frames", type=int, default=16)
    a = ap.parse_args()
    path = a.file
    out = a.out or (os.path.splitext(path)[0] + "_gate")
    os.makedirs(out, exist_ok=True)
    info = probe(path)
    streams = info.get("streams", [])
    fmt = info.get("format", {})
    dur = float(fmt.get("duration", 0))
    vid = next((s for s in streams if s["codec_type"] == "video"), None)
    aud = next((s for s in streams if s["codec_type"] == "audio"), None)
    print(f"file: {path}")
    print(f"duration: {dur:.2f}s  size: {int(fmt.get('size',0))/1e6:.2f} MB")
    flags = []
    if vid:
        print(f"video: {vid['width']}x{vid['height']} {vid['codec_name']} "
              f"fps={eval(vid.get('r_frame_rate','0/1')):.0f}")
        if vid["width"] < 1280:
            flags.append("resolution below 720p")
        sheet = contact_sheet(path, out, dur, a.frames)
        if sheet:
            print(f"contact sheet: {sheet[0]} ({sheet[1]} frames) — LOOK AT IT")
        black = spans(path, "blackdetect=d=0.4:pix_th=0.10", "black")
        # ignore a short fade-in/out at the very edges
        black = [(s, e) for s, e in black if not (s < 0.6 or e > dur - 0.6)]
        if black:
            flags.append(f"black spans mid-video: {black}")
    if aud:
        loud = loudness(path)
        if loud:
            print(f"loudness: {loud['lufs']} LUFS, true peak "
                  f"{loud['true_peak_db']} dB, LRA {loud['lra']}")
            if not (-16 <= loud["lufs"] <= -8):
                flags.append("loudness outside -16..-8 LUFS")
            if loud["true_peak_db"] > -0.5:
                flags.append("true peak above -0.5 dB (clipping risk)")
        sil = [(s, e) for s, e in spans(path, "silencedetect=n=-45dB:d=0.5",
                                        "silence") if e - s > 0.5
               and not (s < 0.6 or e > dur - 0.6)]
        if sil:
            flags.append(f"silence >0.5s mid-file: {sil}")
    elif vid:
        flags.append("NO AUDIO TRACK — sound dimension scores 1")
    print("FLAGS:", "; ".join(flags) if flags else "none (technical only — "
          "the rubric still decides)")
    print(TEMPLATE.format(path=path))

if __name__ == "__main__":
    main()
