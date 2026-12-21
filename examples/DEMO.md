# DEMO — three impossible tasks, one agent that learned

Recorded 2026-12-21, locally. In each case the agent started without the
capability, searched skills.sh with `scripts/search_skills.py`, audited
candidates with `scripts/audit_skill.py` plus a manual read, installed the
winner in a sandbox, executed, and verified the output with numbers.
Nothing was published.

## 1. Engineering — "Design me a phone stand I can 3D-print"

A chat can describe a phone stand. It cannot hand you a valid STEP file.

- **Candidates** (`npx skills find "cad 3d model step stl"`):
  `earthtojake/text-to-cad@cad` **16,800 installs**;
  `baratilab/mechanical-engineering-skills@parametric-part-cad` 245;
  `jablonkai/skills@freecad` 80; others under 75. One candidate dominates
  by ~70x, so this was a single-candidate audition against the task's own
  acceptance checks, stated honestly rather than staged as a tournament.
- **Security audit**: `REVIEW` — the only flag is the declared install
  step (`uv tool install cad`) in its own setup instructions. No
  destructive shell, no credential access, no exfiltration patterns in
  18 files scanned. SKILL.md read in full before use.
- **Winner**: text-to-cad (build123d parametric models, STEP/STL export).
- **Execution**: installed the skill, installed its `cad` tool (0.11.30),
  wrote a parametric model: 70x45 mm base, 5 mm walls, 45 mm back wall,
  front lip, four M5 clearance holes. Bounds asserted in the model body.
- **Verified output**:
  - `demo-output/phone_stand.step` — 49 KB, ISO-10303-21 header,
    AP242 schema, Open CASCADE kernel.
  - `demo-output/phone_stand.stl` — 23 KB, 460 triangles, byte count
    exactly matches the binary STL structure (84 + 460x50).
  - `cad model inspect`: bounds **70 x 45 x 50 mm**, volume
    **35,225 mm3**, 1 part.
- **Time**: ~5 min including one-time kernel download (~240 MB) and tool
  install; the build itself took 21 s cold.

## 2. Video — "Make me a motion-graphics video about this idea"

A chat can write a script. It cannot render you an MP4.

- **Candidates**: `heygen-com/hyperframes@hyperframes-cli` **~2.0M
  installs** (the motion-graphics skill itself); then
  `affaan-m/ecc@video-editing` 24,000; remotion skills ~9,600 and below.
- **Security audit**: HyperFrames flagged `REJECT` by the scanner for
  "credential access" — manual read showed a false positive: its Lambda
  reference *documents* that AWS credentials must be configured for
  optional cloud rendering. No secret reading or exfiltration. Downgraded
  to REVIEW, cloud paths not used.
- **Audition reality**: HyperFrames installed and scaffolded fine, but
  its renderer needs a Chrome it could not provision in this sandbox
  (cache-permission refusal, then the system Chromium refusing to start
  headless). The famous winner **failed the environment**, so the loop
  fell back to the next candidate — exactly what an audition is for.
- **Fallback winner**: `affaan-m/ecc@video-editing` (audit `REVIEW`, one
  flag: an ElevenLabs API-key env reference in an example; not used).
  Its FFmpeg layer rendered the composition: PIL-drawn animated frames
  encoded with libx264. The HyperFrames HTML composition is kept in
  `demo-output/video/index.html` for a machine where Chrome works.
- **Verified output** (`ffprobe` on `demo-output/audition.mp4`):
  H.264, **1920x1080, 30 fps, 10.00 s**, 194,733 bytes. Three animated
  scenes: "Your agent can't do everything." / "So it learns." with a
  progress bar / the audition ring and tagline.
- **Time**: ~8 min including the failed HyperFrames attempts; the
  fallback render itself took under 10 s.

## 3. Music — "Compose me a short theme tune"

A chat can hum in text. It cannot give you an MP3 and a MIDI score.

- **Candidates**: `elevenlabs/skills@music` 22,400 installs — but it
  needs an ElevenLabs API key we don't have, so it fails the gate on
  availability, not quality. `sjy051/music-composition` 549 — audit
  `REVIEW`, but its own description says it does **not** generate MIDI
  or audio. `cnemri/programmatic-music-skill@programmatic-music` 35 —
  small, but it is exactly the capability: compose and render real
  music in code with music21.
- **Security audit** (programmatic-music): `REVIEW`, flags are its
  declared installs (`pip install music21`, fluidsynth/ffmpeg). Read
  before use.
- **Winner**: programmatic-music. Installed music21 10.5.2. FluidSynth
  is unavailable in this sandbox, so the render layer is a small numpy
  synth driven by the score's exact note events — stated plainly, not
  dressed up as a soundfont render.
- **Execution**: 8 bars, C major, 120 BPM, I-V-vi-IV, written melody,
  chord voicings, bass line, kick/hat pattern — **136 note events**
  across 4 parts, following the skill's workflow (form decided in words
  first, flat parts at absolute offsets, velocity shaped by hand).
- **Verified output**:
  - `demo-output/audition_theme.mp3` — MP3, 44.1 kHz, **17.0 s**,
    409,435 bytes; `volumedetect`: mean **-21.1 dB**, max **-1.6 dB**
    (audibly not silence, not clipping).
  - `demo-output/audition_theme.mid` — 1,427-byte MIDI score.
  - `demo-output/audition_theme.wav` — lossless render, RMS 0.091.
- **Time**: ~4 min including music21 install; compose+render 1.5 s.

## v2 — the quality gate applied (2026-12-21, second pass)

Mohamed rejected the v1 outputs as not good enough. The skill now carries
an explicit quality gate (`skills/audition/references/quality-bar.md`):
audition scores output quality, not just whether it ran; after executing,
the agent inspects frames/levels itself, critiques, and redoes until the
output clears the bar. The v2 artifacts below were produced by following
that gate — including redoing a CAD render whose first version looked
cheap, re-mastering music that measured -3 LUFS (brick-walled), and
fixing tofu glyphs spotted in extracted frames. They are proof the skill
itself now demands the strong result, not a human polishing afterwards.

- **Video** `demo-output/audition_v2.mp4` — 26.0 s, 1920x1080, 30 fps, 8.3 MB, H.264+AAC, mixed audio -12.4 LUFS / true peak -0.7 dB.
  Kinetic typography with easing, Arabic subtitles, a code-animated
  character (Pip: squash & stretch, blinking, arms, expressions) who
  hops in, catches the request cards, runs the five-step loop, conducts
  the three finished domains under confetti, and lands inside the logo
  ring. Locally composed music + synced whoosh/pop/ding SFX. Skill
  search for this pass: HyperFrames ~2.0M installs (known to fail in
  this sandbox), remotion-render ~148K, motion-art-direction 12.6K —
  execution stayed on the proven local PIL/FFmpeg layer.
- **Music** `demo-output/audition_theme_v2.mp3` (+ `.wav`, `.mid`) —
  36.8 s, 16 bars at 112 BPM, Am-F-C-G, 319 note events: written melody,
  pads, bass with octave hops, arpeggio, kick/snare/hats, stereo delay
  and generated reverb, section dynamics (sparse intro, build, peak,
  breakdown, lift). Measured: integrated **-10.1 LUFS**, true peak
  **-1.3 dB**, loudness range **5.1 LU** (v1 was 17 s at mean -21.1 dB).
- **CAD render** `demo-output/phone_stand_render_v2.png` — 1920x1440
  product shot from the same verified STL (70x45x50 mm): z-buffer
  rasterizer, studio gradient, key/fill light, specular, soft shadow,
  a phone resting in the stand with a lit screen, dimension chips.
  STEP/STL unchanged and still verified.

### Against the mergeable demo v2 benchmark

Benchmark: `previews/mergeable-demo-v2.mp4`, 32 s — clean dark UI,
kinetic type, flying PR cards with CLOSED stamps, typing terminal,
counting score dial, real-PR score cards, confetti, synced sound.
Mohamed liked it a lot; it is the bar.

| Criterion | mergeable benchmark | audition v2 | Verdict |
|---|---|---|---|
| Motion | Cards fly/stamp, dial counts, terminal types | Character animation (squash/stretch, blink, arms), ring run, confetti, easing everywhere | audition ahead on character; benchmark ahead on UI-object choreography |
| Transitions | Scene flow with progress bar | Crossfades, palette shifts per scene, whip exits | Comparable; benchmark's persistent progress bar is a nice touch we lack |
| Typography | Clean, concrete, product-like | Gradient kinetic type + Arabic, bigger and bolder | audition bolder; benchmark more restrained/professional |
| Sound | Synced effects | Full composed theme (36.8 s standalone) + synced SFX | audition ahead |
| Story | Concrete: slop PRs get closed, scores prove it | Emotional: a little agent learns three impossible things | Benchmark's proof is more concrete; audition's is more memorable/shareable |
| Polish | Very clean, consistent UI system | Richer colour/depth, but character is simple vector shapes | Benchmark still cleaner frame-to-frame |

Honest summary: audition v2 beats the benchmark on character animation,
music, colour/depth, and emotional story; it does **not** yet beat it on
UI concreteness and frame-to-frame cleanliness. That is the next bar.

## What this proves, and what it doesn't

Proves: the loop works end to end on three unrelated domains in one
session — search, audit, install, execute, verify — including two real
fallbacks when the famous candidate couldn't run here. The deliverables
are files a plain chat cannot produce: a printable STEP part, a rendered
MP4, a composed MP3+MIDI.

Doesn't prove: that the chosen skills are the best possible (adoption
ranking plus one environment is a small sample), that the security audit
catches clever malice (it is a pattern scan plus a read), or that the
outputs are professional-grade art. They are real, verified artifacts —
the floor the loop guarantees, not the ceiling.
