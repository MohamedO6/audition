# What good looks like

`audition.py rubric <type>` prints the scoring rules and one section below, so there is
no need to read this whole file.

## scoring

Score each point 0 to 5 on the output itself: frames you viewed, sound you measured, a
page you opened. 5 = professional launch work. 4 = strong and shareable. 3 = competent,
nothing broken. 2 = visibly rough. 1 = broken or a raw template. 0 = missing.

Pass = average 4 or more and nothing below 3. Each round, write down the three weakest
things with their time or place, fix at least the worst so the audience can tell, and
look again. Three rounds at most, then deliver and name what is still weak.

Language: match the user's, everywhere the audience reads or hears it. Missing glyphs,
unjoined Arabic or reversed right-to-left text fail the check.

## video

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

## audio

1. **Arrangement** — melody + harmony/pads + bass + rhythm, sections
   that build, breathe, resolve. Raw note dumps fail.
2. **Sound design** — harmonics, envelopes, stereo width, delay/reverb;
   no bare sine/square leads.
3. **Dynamics & mastering** — loudness range exists, −10 to −14 LUFS,
   true peak < −1 dB, no clipping, no brick-wall, fades in/out.
4. **Fit** — tempo/key/mood serve the picture or brief; hits land where
   the edit needs them.

Verify with `ffprobe` + `loudnorm`/`volumedetect` and report the numbers.

## 3d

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

## web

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

## slides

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

## docs

1. **Formatting** — consistent styles, clear typographic hierarchy,
   zero layout overflow or orphan headings.
2. **Accuracy** — checked totals/formulas/values, no placeholders, no
   broken references or failing tests.
3. **Visual preview** — inspect rendered page images / screenshots, not
   just raw source.
4. **Locale** — in the user's language, correctly shaped and localised.
