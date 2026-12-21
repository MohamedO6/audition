# audition — learn how to learn

**Don't collect skills. Acquire capabilities.**

## Install

```bash
npx skills add MohamedO6/audition
```

Works with Claude Code, Codex, Cursor and other Agent Skills hosts.
Then just ask for the outcome — audition triggers when the task needs a
capability your agent does not have yet.

![audition demo](assets/demo.gif)

30-second demo with sound: [assets/demo.mp4](assets/demo.mp4)


Your coding agent's ceiling is the skills it already has. Ask it for
something outside that ceiling — a printable CAD part as a valid STEP
file, a motion-graphics video, a checked financial model — and it
improvises plausible text instead of the real artifact.

`audition` is the meta-skill that fixes that. Before starting a task it
cannot do well alone, your agent:

1. **Detects the capability gap** — names exactly what it is missing.
2. **Searches skill registries** (skills.sh and friends) for the best
   existing skills for that job, ranked by real adoption.
3. **Security-audits the candidates** — a skill runs with full agent
   permissions, so nothing installs unread.
4. **Auditions the finalists** on a miniature of your actual task, in a
   sandbox, scored by automated checks on the output.
5. **Installs only the winner**, executes your task with it, and
   remembers the choice for next time.
6. **Runs a scored quality gate before delivering** — the output is
   inspected (frames extracted and looked at, audio measured, render
   opened), scored against a written rubric for its type, critiqued,
   and re-rendered until it passes (average ≥ 4/5, no dimension
   below 3) or the shortfall is reported honestly. Version one never
   ships just because it works.

**Anyone can use it, in any language.** Audition matches the user's
language — conversation and deliverable alike — with correct script
rendering (RTL shaping, diacritics, CJK). No language is assumed or
privileged.

## The quality bar lives in the skill

Most agent output fails on taste, not correctness: static slides
pretending to be video, grey renders, raw note dumps. Audition treats
quality as part of the product. `skills/audition/references/
quality-bar.md` carries per-type rubrics (video: hook, typography,
motion, depth, pacing, sound, story, polish — with concrete anchors
like hero type ≥ 8% of frame height and scenes ≤ ~4 s), the
inspection protocol, and a critique template. `scripts/
quality_gate.py` generates the evidence to score against: contact
sheet, loudness/silence/black-frame probe.

## Why not a skill finder?

Skill finders hand you a list and leave the choosing, vetting, trying,
and risk to you. Audition's deliverable is not a list — it is the
finished task, produced by the best tool for it, proven on your own
work before it touches it. Search is step 2 of 7, not the product.

## What's in here

- `skills/audition/SKILL.md` — the loop, as an Agent Skill
  (Claude Code / Codex / Cursor-style hosts).
- `scripts/search_skills.py` — registry search + adoption ranking
  (wraps the skills.sh CLI, stdlib only).
- `scripts/audit_skill.py` — pre-install security scan for skill
  folders: destructive shell, pipe-to-shell, credential access,
  exfiltration, obfuscation, undeclared installs.
  Verdicts: `ADOPT` / `REVIEW` / `REJECT`.
- `scripts/quality_gate.py` — output inspector for the critique loop:
  frame contact sheet, loudness/silence/black-frame probe, scored
  critique template (PASS = avg ≥ 4/5, no dimension < 3).
- `skills/audition/references/quality-bar.md` — the written quality
  bar: per-type scored rubrics, inspection protocol, language rule
  (match the user, any language), automatic-fail list.
- `tests/` — unit tests for both scripts.
- `examples/DEMO.md` — a recorded end-to-end run: an impossible-for-chat task,
  the candidates, the audit, the winner, and the verified output.

## Honest limits

- Adoption ranking inherits registry bias; the audition step exists
  because stars alone don't prove a skill works on your task.
- The security audit is a basic pattern scan, not a proof of safety.
  It catches the obvious and forces a read of the rest.
- Acquiring a capability costs time and tokens up front; it pays off
  when the task truly needs the artifact, not for everyday chat.

MIT.
