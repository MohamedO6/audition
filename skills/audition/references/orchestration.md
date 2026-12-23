# Orchestration — the model conducts, skills perform

Acquiring specialists is half of Audition. The other half is **management**:
the model is the conductor of the orchestra, not a fifth violinist. It
plans the composition, assigns each component to a skill, tracks every
component's state, inspects every handoff, recovers from failures without
drama, and decides when the result is done. Skills perform crafts; the
model owns coherence, quality, and the deadline.

This protocol applies whenever a task has two or more components (see
`multi-skill-planning.md` for the Capability Map it operates on). For a
genuinely single-craft task, run the plain 7-step loop — conducting a
soloist is overhead.

## 1. The conductor's job

The model, and only the model, is responsible for:

- **The plan**: the Capability Map, acceptance criteria per component and
  for the whole, and the composition layer (one story, one identity, one
  rhythm) fixed before any skill runs.
- **Assignment**: which skill owns which component, chosen by audition
  results — never by fame, never by habit.
- **State**: knowing, at every moment, what is pending, running, blocked,
  done, or failed — from the state file, not from memory.
- **Handoffs**: inspecting every component output before it feeds the next
  component. A weak output never propagates downstream.
- **Recovery**: when a skill fails or underdelivers, executing the failure
  ladder (§4) without asking the user to debug your orchestra.
- **The stop decision**: shipping when the whole gate passes, or reporting
  honestly after the attempt budget — never polishing forever, never
  shipping v1.

What the conductor does **not** do: perform a component natively that a
specialist would visibly beat, just because starting a skill feels slower;
or acquire a skill for glue work it already does well.

## 2. State file — the score the conductor reads

Before executing, write `audition-state.md` (or `.json`) next to the
working files. It is the single source of truth; update it at every state
change, and re-read it after any interruption instead of reconstructing
from chat history.

```markdown
# Audition state — <deliverable>
Goal: <one sentence, audience, feeling>
Budget: <time / rounds / cost ceiling agreed or assumed>
Composition: story=<...>, identity=<palette/type/voice>, rhythm=<...>

| # | Component | Skill | State | Attempts | Output | Gate |
|---|-----------|-------|-------|----------|--------|------|
| 1 | Script    | owner/repo@skill | done    | 1 | script.md        | pass 4.5 |
| 2 | Animation | owner/repo@skill | running | 1 | scenes/          | — |
| 3 | Voice     | TBD audition     | pending | 0 | voice.wav        | — |
| 4 | Music     | owner/repo@skill | blocked | 2 | —                | fail: flat |
| 5 | Edit/mix  | native (ffmpeg)  | pending | 0 | final.mp4        | — |

Decisions log:
- <time> Music candidate A disqualified (environment: no FluidSynth); B auditioning.
- <time> Voice starts only after script gate passes (dependency).
```

States: `pending` (waiting on dependencies or audition), `running`,
`blocked` (dependency failed or output rejected — reason required),
`done` (gate passed, output frozen), `failed` (attempt budget exhausted —
escalate per §4). A component is never silently stuck: if it is not
`done`, the state file says why.

## 3. Handoff protocol — nothing weak crosses a boundary

Every component output is a contract, specified in the Capability Map
before execution: **format, location, and a one-line summary** of what it
contains. When a skill finishes a component, the conductor:

1. **Verifies the artifact exists and parses** (file opens, dimensions /
   duration / totals / schema check out — numbers, not vibes).
2. **Scores it against that row's quality gate** (`quality-bar.md`),
   inspecting the actual output: frames, render, audio, values.
3. **Pass** → mark `done`, freeze the output, unblock dependents, hand
   the next component the artifact **plus the shared constraints**
   (identity, timing grid, terminology) it must honour.
4. **Fail** → the output does not travel. Mark `blocked` with the exact
   weakness, and run the failure ladder on that component alone. Downstream
   components keep waiting; assembling around a weak part only makes the
   whole gate fail later at higher cost.

Handoff summaries are short and factual ("voice.wav, 31.2s, Arabic,
−16 LUFS, script v3") so the receiving skill — and the conductor after a
context reset — needs nothing else to proceed.

## 4. Failure ladder — recover in order, with a budget

When a component fails (skill errors, environment missing, output below
gate), climb this ladder in order. **Budget: at most 3 attempts per
component** across the ladder, then escalate.

1. **Retry with a fix** — if the failure is understood and cheap (wrong
   parameter, missing flag, format mismatch), fix and re-run once.
2. **Swap the performer** — audition the next candidate from that row's
   shortlist. Record why the first was disqualified
   (`audition.py memory disqualify`) so it is never retried blindly.
3. **Simplify the component** — reduce its ambition to what available
   skills do excellently (shorter scene, simpler arrangement, static
   chart instead of animated) and redesign neighbours around it. A simple
   component done beautifully beats an ambitious one done badly.
4. **Perform it natively** — the model does the component itself, stating
   the quality ceiling honestly in the scorecard.
5. **Escalate to the user** — only when the whole deliverable's value
   hinges on this component and all four rungs failed. Present what was
   tried, the best partial result, and the real options. Never escalate a
   failure you have not yet tried to recover from.

Parallel components never wait for a failing sibling unless they depend on
its output. One component's ladder-climbing is not a reason to stall the
orchestra.

## 5. Context and cost management

- **The state file is the memory.** Keep summaries, scores, and decisions
  there; do not carry five components' raw outputs in context. Load a
  component's detail only when inspecting its handoff or fixing it.
- **Spend where the audience looks.** Budget audition rounds, renders, and
  retries by component visibility: the hero scene and the hook earn three
  rounds; background music and captions earn one good pass.
- **Know the stop conditions before starting**: whole-gate pass
  (avg ≥ 4.0, no dimension < 3), attempt budget exhausted, or the user's
  time/cost ceiling hit — whichever comes first. On stopping short,
  deliver the best assembled version with the shortfall named, not silence.
- **Reuse before re-acquiring.** A remembered winner for a component
  (Step 1 memory check) skips search and audition; re-audition only on
  failure or staleness.

## 6. Decide alone vs. ask the user

The conductor decides alone, without interrupting:

- Which skills to audition, swap, or disqualify; retry/simplify/native
  calls on the failure ladder; component-level taste within the agreed
  identity; scheduling and parallelism; when a component gate passes.

The conductor asks the user only when:

- A core requirement is genuinely missing (product name, target format,
  language) and no sensible default exists — at most 1–2 crisp questions,
  up front, never mid-performance.
- The deliverable's direction itself must change (failure ladder rung 5,
  or the whole-gate reveals the concept doesn't work).
- Spending real money, publishing, sending, or anything irreversible or
  in the user's name is next. That always waits for explicit approval.

Everything else is reported, not asked: progress at real milestones
(map ready, components done, whole gate result), in the user's language,
with scores and evidence — not a stream of micro-updates.

## 7. Worked example — 30-second launch film

1. **Plan.** Map written: script, animation, voice, music, edit (native),
   captions (native). Identity: violet/green on ink, Inter. Rhythm: cuts
   on 112 BPM grid. Budget: 3 rounds whole-gate.
2. **Acquire.** Auditions per row in parallel where independent: script
   and music search first (no dependencies), animation and voice wait for
   the script's beats but their *searches* start immediately.
3. **Perform.** Script gate passes (reads aloud 28s, hook at 2s) → frozen.
   Voice and music run in parallel; animation renders scenes against the
   beat grid.
4. **Handoffs.** Music v1 inspected: flat, no dynamics → `blocked`,
   ladder rung 1 retry with arrangement brief → v2 passes. Voice verified
   31.2s, intelligible, correct language → `done`. Animation frames
   inspected: one static hold of 3s → fix that scene only.
5. **Assemble.** Edit syncs cuts to downbeats, ducks music under voice,
   captions burned in with correct shaping. Creative-surplus moment: logo
   converges on the final downbeat as the voice lands the tagline.
6. **Whole gate.** Scored on craft + coherence: story 5, identity 5,
   rhythm 4, handoffs 4 → pass. Scorecard delivered; winners remembered
   per component for the next film.

Total user interruptions: zero after the initial request. That is the
standard this protocol exists to meet.
