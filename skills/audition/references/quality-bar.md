# The quality bar — scored, inspected, iterated. Never "first attempt".

A file that merely exists is a failed audition. Every output is judged
against the rubric for its type, **scored dimension by dimension on the
actual output** (frames you looked at, audio you measured, render you
opened), and improved until it passes or the attempt limit is hit.
"Correct" is the floor, not the bar. The bar is: *this visibly looks
labored over by someone with taste.*

## Language rule (language-agnostic, hard)

**Anyone, in any language, can use this skill.** Nothing in the loop
assumes Arabic, English, or any other language:

- **Match the user's language** — in conversation and in every word
  the audience sees or hears (on-screen text, captions, voiceover,
  labels, lyrics). Detect it from the user's request; if they ask in
  Arabic, deliver in Arabic; Spanish in, Spanish out.
- **One consistent language per output**, unless the user explicitly
  asks for bilingual. Random second-language flavour text reads as
  unfinished in every culture.
- **Render the script correctly**: proper shaping/RTL for Arabic,
  Hebrew, Persian, Urdu; correct diacritics for Vietnamese, Polish,
  Turkish; CJK fonts where needed. Missing glyphs (tofu), broken
  shaping, or reversed RTL text are automatic quality-gate failures —
  check the actual frames, in the actual script.
- Numbers, dates, and units follow the user's locale conventions.

## Scoring anchors (0–5)

| Score | Meaning |
|---|---|
| **5** | Studio / launch-grade — indistinguishable from curated craft |
| **4** | Strong, intentional, shareable — clear taste and polish |
| **3** | Competent floor — works and reads cleanly, nothing broken |
| **2** | Noticeably rough — cheap scene, awkward layout, audible flaw |
| **1** | Broken or templated — slideshow, grey mesh, tofu glyphs, raw dump |
| **0** | Missing or unusable |

## The gate (mandatory, every deliverable)

```text
render v1
loop up to 3 improvement rounds:
    inspect   -> extract frames / open the render / measure the audio
    score     -> fill the rubric below, honestly, per dimension (0–5)
    critique  -> name the 3 weakest things, in writing, with timestamps
    if PASS: break
    fix at least the worst weakness (preferably all three), re-render
deliver + report: final scores, what each round fixed, what still falls short
```

**PASS = average ≥ 4.0 AND no dimension below 3.** A single 2 fails the
gate no matter how good the rest is — one cheap scene, one clipped word,
one silent second is what the audience remembers.

Hard rules of the gate:

- **Never deliver v1.** Version one exists to be critiqued. Even if v1
  "works", it goes through inspection and at least one scored critique.
- **Inspect the artifact, not the source.** Extract frames across the
  whole video (contact sheet, ≥1 frame per scene plus scene peaks),
  view key frames at full resolution, probe loudness/duration, open the
  render. Judging from code or intentions is a gate failure.
- **Score against the rubric, not against effort.** "I spent long on
  it" is not a dimension. If a frame looks templated, the score says so.
- **Fixes must be visible.** Each round changes something the audience
  can see/hear (scale, pacing, composition, sound), not just internals.
- **Honest shortfall.** If 3 rounds do not reach PASS, deliver the best
  version with the failing dimensions named plainly. Never inflate
  scores to pass your own gate.
- Use `scripts/quality_gate.py <file>` to generate the contact sheet,
  technical probe (duration, resolution, loudness, silence, black
  frames, CAD framing), and critique template, and `--score` to compute
  a deterministic PASS/FAIL verdict.

## Video / motion graphics rubric

Score each 0–5. Anchors: 5 = product-ad / launch-film level,
3 = competent but forgettable, 1 = slideshow with fades.

1. **Hook (first 2 seconds).** A claim, number, or image that earns the
   next 30 seconds. Hero type ≥ 8% of frame height. No logo-first
   throat-clearing, no slow fade from black.
2. **Typography.** One strong typeface family, real hierarchy (hero /
   support / caption clearly separated), deliberate tracking, accent or
   gradient treatment on the key word, generous margins (≥ 5% of frame
   width), nothing clipped, no missing glyphs or broken script shaping,
   one consistent language matching the user.
3. **Motion.** Everything eases (ease-out entrances, ease-in-out moves,
   overshoot on pops, anticipation before slams). Nothing teleports,
   nothing moves linearly, nothing sits dead: every frame has motion —
   camera drift, particles, counters, glow breathing. Stamps/slams get
   impact: scale punch + shake + flash + sound, together.
4. **Depth & composition.** At least three layers (background gradient/
   glow/texture, mid subject, foreground accents), vignette, film grain
   or equivalent finish. Flat single-colour slides are banned. Dead
   space is a choice, not an accident: no scene may be mostly empty
   while its text huddles in a corner.
5. **Pacing & editing.** Scenes ≤ ~4 s unless the content earns longer;
   cuts land on beats or voiceover phrases; transitions are designed
   (whip, scale, mask, match-cut) — dry hard cuts only as deliberate
   beat hits. The edit accelerates into the payoff and breathes at the
   end card. If a scene can be deleted without loss, delete it.
6. **Sound.** Voiceover (in the user's language) or music carries the
   story; SFX are synced to visual events (whoosh, stamp, tick, riser,
   hit). Mixed, faded, loudness-checked: roughly −10 to −14 LUFS
   integrated, true peak < −1 dB, no clipping, no unexplained silence
   > 0.5 s.
7. **Story & proof.** One idea per scene; the claim is shown with real
   evidence (real numbers, real output, real screenshots/renders), not
   adjectives. The end card states the name and the one-line promise.
8. **Polish.** No rendering artifacts, no aliased text, no banding
   without grain/dither, consistent palette and corner radii, captions
   (if any) never cover the subject. Watched at phone size, it still
   reads.

Automatic fails (score the dimension 1 and redo): static slide scenes,
default-font-at-default-size text, centred-everything layouts, a second
language sneaking in unasked, tofu/broken RTL shaping, mascot/cartoon
filler instead of product proof, a scene that is >60% empty darkness.

## Music / audio rubric

1. **Arrangement** — melody + harmony/pads + bass + rhythm, sections
   that build, breathe, resolve. Raw note dumps fail.
2. **Sound design** — harmonics, envelopes, stereo width, delay/reverb;
   no bare sine/square leads.
3. **Dynamics & mastering** — loudness range exists, −10 to −14 LUFS,
   true peak < −1 dB, no clipping, no brick-wall, fades in/out.
4. **Fit** — tempo/key/mood serve the picture or brief; hits land where
   the edit needs them.

Verify with `ffprobe` + `loudnorm`/`volumedetect` and report the numbers.

## CAD / 3D / image rubric

1. **Product-shot presentation** — chosen camera, studio gradient,
   key + fill light, specular highlight, soft contact shadow, context
   prop when it helps. Grey wireframe / triangulation lines fail.
2. **Readability** — the shape reads instantly at thumbnail size;
   nothing cropped; correct side facing camera.
3. **Annotation** — clean caption + dimension/spec chips in the user's
   language, real measured values.
4. **Geometry truth** — bounds, volume, file parses cleanly (valid STEP
   framing / byte-exact binary STL); beauty never substitutes for
   correctness. Report the measurements.

## Web / UI / app rubric

1. **Visual hierarchy & craft** — deliberate typography, cohesive palette,
   generous spacing, zero generic boilerplate feel.
2. **Responsiveness & states** — works on desktop and mobile viewports,
   including a real browser window. 1920×1080 leaves about 1920×870 under
   the tabs and address bar, which is wider than 16:9, so a layout checked
   only at 16:9 can have text sliding over the picture. Check every step
   or slide, not just the first view;
   hover, focus, loading, empty, and error states are handled cleanly.
3. **Interactivity & correctness** — real flows work end-to-end with
   zero console errors, broken links, or placeholder copy.
4. **Language & accessibility** — user's language throughout (with proper
   `dir="rtl"` when needed), legible contrast, keyboard navigation.

## Slides / presentation rubric (web, PPTX, PDF)

1. **Fidelity** — exactly the number of slides asked for, and every number,
   name, and unit matches the user's source. Anything you computed or
   simulated yourself is labelled as yours, never passed off as theirs.
2. **Legibility** — readable from the back of a room; one message per slide;
   no text over a busy picture; nothing overlapping at the size it will be
   shown.
3. **Delivery** — forward, back, and impatient double presses all land on the
   right slide; it still runs offline if the room has no network; a PDF
   export has the right page count and no half-finished animation frames.
4. **Craft** — motion explains something, consistent type and palette, none
   of the usual template look.

## Documents / data / code rubric

1. **Formatting** — consistent styles, clear typographic hierarchy,
   zero layout overflow or orphan headings.
2. **Accuracy** — checked totals/formulas/values, no placeholders, no
   broken references or failing tests.
3. **Visual preview** — inspect rendered page images / screenshots, not
   just raw source.
4. **Locale** — in the user's language, correctly shaped and localised.

## Critique template (fill every round, keep with the deliverable)

```text
Round N — <file> — scores: hook _ typography _ motion _ depth _
pacing _ sound _ story _ polish _  (avg _, min _)  PASS / FAIL
Three weakest things (with timestamps):
1. ...
2. ...
3. ...
Fixes applied this round: ...
Still short: ...
```

## Taste rules (all outputs)

- No static slides pretending to be a video.
- No dry cuts, no default fonts, no centred-everything without hierarchy.
- No raw note dumps pretending to be music.
- No grey renders pretending to be product shots.
- No second language "for flavour". Match the user's language,
  any language, rendered correctly.
- If it would embarrass the user in front of their audience, it has not
  passed, however correct it is.
