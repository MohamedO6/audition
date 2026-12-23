# Multi-skill planning — compose specialists, don't improvise solo

One skill rarely makes a great deliverable. A launch video is not "a video
skill": it is a script, animation, voice, music, and editing, each with its
own craft. Audition's job on any non-trivial task is to **plan the
composition first**, acquire the best specialist for each component through
the audition loop, and merge their outputs into one coherent whole that is
better than the sum of its parts.

This file is the executable version of that planning. Follow it literally:
produce the Capability Map as an artifact before searching, and keep it
updated as winners are chosen.

## Step 0 — Plan before searching

Never search first. Searching first anchors you to whatever skill is famous
for the whole task and produces one mediocre generalist instead of five
excellent specialists.

1. **Restate the deliverable** in one sentence, with its audience and the
   feeling it must create ("a 30-second launch film that makes developers
   want to star the repo").
2. **Decompose into components.** List every craft the deliverable needs.
   For each component ask: *would a specialist visibly beat me doing this
   natively?* If yes, it needs a skill. If no (plain text, simple glue
   code, file conversion you already do well), mark it `native` and do it
   yourself — acquiring a skill for it is waste.
3. **Write acceptance criteria per component** (measurable: format,
   dimensions, duration, loudness, palette, tone) **and for the whole**
   (one story, one visual identity, one rhythm, one language).
4. **Decide the composition layer up front**: the unifying story, identity
   (palette/type/voice), pacing, and where components hand off to each
   other. Composition is planned, not discovered at merge time.

## The Capability Map (required artifact)

Before any search, write this table (in your working notes / scorecard).
One row per component:

| Component | Skill needed? | Candidate skill | Why this one | Inputs | Outputs | Depends on | Quality gate |
|---|---|---|---|---|---|---|---|
| Script/story | yes | `<owner/repo@skill>` | won audition: tightest 30s arc | product facts, audience | timed script w/ beats | — | reads aloud ≤30s, hook in 3s |
| Animation | yes | `<owner/repo@skill>` | real motion, not slides | script beats, palette | rendered scenes | script | frames inspected, easing, no static holds >2s |
| Voice | yes | `<owner/repo@skill>` | natural, correct language | script | WAV narration | script | intelligible, no synth artifacts |
| Music | yes | `<owner/repo@skill>` | composed bed, ducking | mood, duration | MP3 bed | script timing | −14 LUFS-ish, under voice |
| Editing/mix | native or yes | ffmpeg / `<skill>` | sync + loudness | all above | final MP4 | animation, voice, music | A/V sync, true peak ≤ −1 dB |
| Captions | native | — | deterministic | script, timing | burned-in subs | edit | correct shaping/RTL, readable |

Rules for the map:

- **Every row names its inputs and outputs with formats.** A component whose
  output format doesn't match the next component's input is a merge failure
  scheduled in advance. Fix formats in the map, not at 2 a.m. during assembly.
- **Dependencies decide order.** Rows with no unmet dependencies run in
  **parallel** (voice and music both wait only on the script). Rows that
  consume another row's output run **sequentially**. Mark merge points
  explicitly — they are where quality usually dies.
- **The "why" column is filled by audition results, not vibes.** Until a
  component's audition runs, it says `TBD — audition top 3`.
- **One skill for the whole task is allowed only when the task is genuinely
  single-craft** (one CAD part, one spreadsheet). Say so in the map and
  justify it; otherwise decompose.

## Acquire per component, not per task

Run the full audition loop (search → security audit → miniature trial →
winner) **independently for each component row**:

- Search both sources: `search_skills.py "<component keywords>"` defaults
  to skills.sh with automatic GitHub fallback; use `--source all` when the
  component is niche and skills.sh coverage is thin. Stars and installs are
  separate signals — compare candidates within a source, then let the
  miniature trial decide across sources.
- The miniature for a component is a miniature **of that component** (5
  seconds of animation, 4 bars of music, one scene of voice), judged
  against that row's quality gate.
- A famous skill that loses its component miniature loses, even if it would
  have been the obvious whole-task pick.
- Every winner passes `audit_skill.py` before install, GitHub-sourced
  included. No exceptions for "it's just the music one".

## Composition: bigger than the sum

Assembling five good parts produces a Frankenstein unless one layer owns
coherence. Before executing components, fix these shared constraints and
hand them to every component:

- **One story**: a single arc every component serves; if a component's
  output doesn't advance it, cut or redo that component.
- **One identity**: palette, typography, voice, and naming shared across
  visual, audio, and text components. Specialists get the identity as
  input, not as a post-hoc filter.
- **One rhythm**: beats/timing grid decided in the script row; animation
  cuts, music accents, and caption changes land on it.
- **Designed handoffs**: transitions between components (scene changes,
  audio ducking under voice, data flowing into charts) are specified in
  the map, not improvised during assembly.
- **Creative surplus**: deliberately plan one moment where components
  combine into something none could do alone (the logo drawn by the
  animation exactly on the music's downbeat while the voice lands the
  tagline). That moment is what people remember and share.

## Two-level quality gate

1. **Component gate**: each row passes its own gate (see
   `references/quality-bar.md`) before it enters assembly. Weak components
   are re-auditioned or re-rendered **alone** — never rebuild the whole
   deliverable because the music was flat.
2. **Whole gate**: the assembled deliverable is inspected end-to-end and
   scored on coherence dimensions in addition to craft: one story? one
   identity? rhythm held? handoffs invisible? A deliverable of five 5/5
   parts that feels stitched together fails the whole gate.
3. Critique names the weakest component or handoff; fix that, re-check the
   whole. Max 3 rounds, then report honestly what remains weak.

## Honest limits — when multi-skill is overkill

- **Coordination cost is real.** Each added skill costs search, audit,
  audition, install, and a merge surface. For a single-craft task, one
  skill (or native work) is faster and often better.
- **Time multiplies.** Five auditions take roughly five times one audition.
  If the user needs something in two minutes, say so and offer the
  single-skill version with its quality ceiling stated.
- **Weakest-link risk.** A component with no good skill available caps the
  whole. The map makes this visible early; downgrade that component's
  ambition or redesign around it instead of discovering it at assembly.
- **More skills ≠ more quality.** Add a specialist only where it visibly
  beats native work. The map's `native` rows are a feature, not a failure.
