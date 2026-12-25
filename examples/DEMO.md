# DEMO — Three Impossible Tasks, One Agent That Learned

Recorded locally in a single session. In each case the agent started with zero
domain skills, searched `skills.sh` with `skills/audition/scripts/search_skills.py`,
audited candidates with `skills/audition/scripts/audit_skill.py` plus a full
manual read, installed the winner in a trial folder, executed the task, and verified
the output with real measurements.

---

## 1. Engineering — *"Design me a phone stand I can 3D-print"*

A plain chat can describe a phone stand. It cannot hand you a valid STEP file.

- **Candidates** (`npx skills find "cad 3d model step stl"`):
  - `earthtojake/text-to-cad@cad` — **16,800 installs**
  - `baratilab/mechanical-engineering-skills@parametric-part-cad` — 245 installs
  - `jablonkai/skills@freecad` — 80 installs
  - One candidate dominated by ~70×, so this was run as an explicit
    single-candidate audition against the task's acceptance checks rather than
    staging a fake tournament.
- **Security audit**: `REVIEW` — the only flag was the declared install step
  (`uv tool install cad`) in its setup instructions. Zero destructive shell,
  credential access, or exfiltration patterns across 18 scanned files.
  `SKILL.md` read in full before use.
- **Winner**: `text-to-cad` (`build123d` parametric models, STEP/STL export).
- **Execution**: installed the skill and its `cad` CLI (`0.11.30`), wrote a
  parametric model (70×45 mm base, 5 mm walls, 45 mm back wall, front lip, four
  M5 clearance holes) with geometry assertions inside the model body.
- **Verified output**:
  - `phone_stand.step` — 49 KB, valid `ISO-10303-21` header, AP242 schema,
    Open CASCADE kernel.
  - `phone_stand.stl` — 23 KB, 460 triangles, byte count matches exact binary
    STL structure (`84 + 460 × 50`).
  - `cad model inspect`: bounds **70 × 45 × 50 mm**, volume **35,225 mm³**,
    1 solid part.
- **Time**: ~5 min including one-time kernel download (~240 MB); cold model
  build took 21 s.

---

## 2. Video — *"Make me a motion-graphics video about this idea"*

A plain chat can write a script. It cannot render an MP4.

- **Candidates**:
  - `heygen-com/hyperframes@hyperframes-cli` — **~2.0M installs**
  - `affaan-m/ecc@video-editing` — 24,000 installs
  - Remotion skills — ~9,600 and below
- **Security audit**: `hyperframes` initially triggered a scanner flag for
  credential references; manual inspection confirmed a benign documentation
  false positive (documenting optional AWS Lambda cloud rendering). Cloud paths
  were left unused.
- **Audition reality**: `hyperframes` installed and scaffolded cleanly, but its
  renderer required headless Chrome that could not start inside the sandbox.
  **The 2M-install leader failed the environment**, so the audition loop fell
  back automatically to the next vetted candidate — exactly what an audition is
  for.
- **Fallback winner**: `affaan-m/ecc@video-editing` (audit `REVIEW`: one
  unused ElevenLabs API-key example). Rendered the composition via its FFmpeg
  layer (`libx264`).
- **Verified v1 output** (`ffprobe`): H.264, **1920×1080, 30 fps, 10.00 s**,
  194,733 bytes.
- **Time**: ~8 min including failed Chrome attempts; fallback render took
  under 10 s.

---

## 3. Music — *"Compose me a short theme tune"*

A plain chat can hum in text. It cannot hand you a mastered MP3 and MIDI score.

- **Candidates**:
  - `elevenlabs/skills@music` — 22,400 installs → required an unavailable
    ElevenLabs API key (failed on environment availability).
  - `sjy051/music-composition` — 549 installs → documentation explicitly states
    it does not generate MIDI or audio.
  - `cnemri/programmatic-music-skill@programmatic-music` — 35 installs → small,
    but directly delivers real music composition and rendering via `music21`.
- **Security audit**: `REVIEW` — declared installs (`pip install music21`,
  `fluidsynth`/`ffmpeg`). Read in full before use.
- **Winner**: `programmatic-music`. Composed an 8-bar C-major 120 BPM score
  (I–V–vi–IV, 136 note events across 4 parts). With FluidSynth unavailable in
  the sandbox, rendered deterministically from exact MIDI note events.
- **Verified v1 output**:
  - `audition_theme.mp3` — 44.1 kHz, **17.0 s**, 409,435 bytes; `volumedetect`
    mean **−21.1 dB**, max **−1.6 dB**.
  - `audition_theme.mid` — 1,427-byte MIDI score.
- **Time**: ~4 min including `music21` install; compose + render took 1.5 s.

---

## v2 — Applying the Scored Quality Gate

Version one proved technical correctness, not craft. Applying the scored
quality gate (`skills/audition/references/quality-bar.md` +
`skills/audition/scripts/quality_gate.py`) caught real defects on inspection —
including a flat CAD render, brick-walled music (−3 LUFS during an intermediate
mix), and missing font glyphs (tofu) spotted in extracted video frames — and
drove targeted re-renders until the outputs cleared the bar:

- **Video (v2)** — 26.0 s, 1920×1080, 30 fps, 8.3 MB, H.264+AAC, integrated
  loudness **−12.4 LUFS**, true peak **−0.7 dB**. Kinetic typography with
  easing, synced locally composed theme + whoosh/pop/ding SFX, and verified
  script rendering across extracted contact-sheet frames.
- **Music (v2)** — 36.8 s, 16 bars at 112 BPM (Am–F–C–G, 319 note events:
  melody, pads, octave bass, arpeggio, kick/snare/hats, stereo delay + reverb,
  section dynamics). Measured: **−10.1 LUFS**, true peak **−1.3 dB**, loudness
  range **5.1 LU**.
- **CAD product render (v2)** — 1920×1440 studio product shot from the exact
  same verified 70×45×50 mm STL (studio gradient, key + fill lighting, specular
  highlight, soft contact shadow, context phone prop, measured dimension chips):

![Phone stand CAD render v2](phone_stand_render_v2.png)

---

## What This Proves — and What It Doesn't

- **Proves:** the 7-step loop works end-to-end across three unrelated domains
  in a single session — including automatic fallbacks when the highest-install
  candidate fails in the local environment — and produces verified binary
  artifacts a plain chat cannot.
- **Doesn't prove:** that adoption ranking alone finds the absolute best skill
  in every niche, or that static regex scanning catches novel zero-day malice.
  Audition guarantees a **verified floor** and transparent reporting, never
  blind trust.
