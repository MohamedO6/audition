---
name: audition
description: "Finds, checks, and tries out existing agent skills for a task, then installs the one that works. Use when the user wants a real artifact or specialized workflow (CAD, video, music, slide decks, web apps, spreadsheets, brand kits, or several of these together) and the agent lacks a strong skill for it, or when they ask to find, compare, or vet skills. Works from a plain request in any language: checks project memory and installed skills, searches skills.sh and GitHub, scans candidates for known dangerous patterns (shell, credentials, prompt injection, hidden Unicode, binaries), tries finalists on a small version of the task in a separate folder, falls back when one fails, scores the result through a quality gate, and remembers winners and failures for the project."
license: MIT
---

# Audition — the skill that gets skills

The user asks for an outcome in their own language. Audition finds existing
skills for that job, scans them for known dangerous patterns, tries the best
ones **on a miniature of the user's real task**, and installs only the winner.
Requests that span several domains are split into components with one skill
each (**Skill Fusion**). The result goes through a scored quality gate and is
delivered with an **Audition Scorecard**, and the project remembers which
skills won and which failed.

> **Script paths:** All `scripts/...` and `references/...` paths below are
> relative to this skill's directory (`skills/audition/`). Use `python3` on
> macOS/Linux or `python` on Windows. All scripts use the Python standard
> library only — zero `pip` installs required.
>
> **Run them from the user's project folder**, giving the full path to the
> script: `python <skill-folder>/scripts/audition.py …`. Memory and trial
> downloads go into `.audition/` of the current folder, so running from inside
> the skill's folder puts them where the next project will not find them.

## When to run (and when to skip)

- **Run Audition** whenever the user asks for a real artifact or specialized
  workflow where "plausible text" is not the deliverable: printable CAD
  (STEP/STL), rendered motion-graphics video (MP4), composed audio/MIDI,
  verified spreadsheets/financial models, slide decks, brand kits, web apps,
  diagrams, PCB layouts, or multi-domain projects.
- **Skip Audition** for everyday chat, quick Q&A, explanations, or simple code
  edits your agent already handles natively.

## Beginner Zero-Prompt Mode

Users should never need to know technical jargon ("AP242 STEP", "LUFS",
"WCAG AA", "motion curves") to get a good result:

1. **Translate the wish into a capability spec.** If the user says *"make me a
   launch video for my app"* or *"اعمل لي براند كامل لمشروعي"*, infer the
   concrete artifact types, measurable acceptance checks, and quality rubric
   automatically.
2. **Ask at most 1–2 crisp questions** ONLY if a core requirement is genuinely
   missing (e.g. product name or target format). Never interrogate the user;
   choose sensible, high-taste defaults for everything else.
   When the user supplies a source (report, brief, dataset), every fact in the
   deliverable comes from it. If they later send a revised source, compare the
   two versions first and carry over what was *removed* as well as what was
   added. A reference file from someone else shows style, not facts.
3. **Skill Fusion (multi-domain requests).** Great deliverables are rarely
   one skill: a launch video is script + animation + voice + music +
   editing, each a specialist craft. **Plan before searching** — decompose
   the task into components, mark what needs a specialist skill vs. what you
   do natively, write acceptance criteria per component and for the whole,
   and produce an explicit **Capability Map** (component → candidate skill →
   why → inputs/outputs → dependencies → quality gate; parallel vs.
   sequential order; merge points). Then run the audition loop per
   component, not per task, and compose the winners under one story, one
   identity, and one rhythm so the result is bigger than the sum of its
   parts. Full procedure, map template, worked example, two-level quality
   gate, and honest overkill limits: `references/multi-skill-planning.md`.
   One skill for the whole task only when it is genuinely single-craft —
   justify that in the map.

4. **Conduct, don't just collect.** With two or more components, the model
   is the conductor: it tracks each component's state
   (pending/running/blocked/done/failed) in a state file, inspects every
   handoff before it feeds the next component (nothing weak crosses a
   boundary), recovers failures by a fixed ladder (retry → swap performer
   → simplify → native → escalate, max 3 attempts per component), manages
   context and cost from the state file instead of memory, decides alone
   on everything except missing core requirements, direction changes, and
   irreversible or paid actions, and owns the stop decision. Full
   protocol with state-file template and a worked example:
   `references/orchestration.md`.

## The 7-step loop

### 1. Detect the capability gap (and check memory first)
Name each missing capability precisely: not `"CAD"`, but `"parametric CAD
exported as valid STEP/STL"`. Then check local memory, installed skills, and
previously disqualified skills in one command:

```bash
python3 scripts/audition.py check "<capability keywords>" --json
```

- If a non-stale remembered winner exists and is installed, jump straight to
  **Step 6** (re-audition only if it fails, is flagged stale `>90d`, or the
  task changes materially).
- Matches carry a `match` ratio. Weak ones are hints, not answers: search
  whenever `skip_search` is false.
- Skip any skill listed in the `disqualified` cache unless the user's
  environment has changed.

### 2. Search the registries
Search skill registries for the named capability, ranked by real adoption:

```bash
python3 scripts/audition.py search "<capability keywords>" --json --limit 8
```

`search` wraps `npx skills find`, strips terminal ANSI codes, deduplicates
candidates, and ranks by install count. It also searches GitHub
(`scripts/search_skills.py --source github|all`, stdlib `urllib.request`
only): forks/archived filtered out, skill-topic repos prioritised, ranked
by stars and recent activity, with automatic GitHub fallback when skills.sh
returns few candidates. Stars and installs are different metrics — never
mix them into one number; each candidate is tagged with its `source` and
must pass the security gate below before any install or execution,
GitHub-sourced included. An optional `GITHUB_TOKEN` env var raises GitHub
rate limits and unlocks code search confirming a real `SKILL.md`. If `npx`
is unavailable, run `python3 scripts/audition.py doctor` to diagnose and
report honestly.

### 3. Security gate (mandatory before any install or execution)
A skill is instructions plus scripts that run with full agent permissions.
**Never install or follow a candidate you have not audited and read.**

Download a candidate without installing it, then audit the folder it prints:

```bash
python3 scripts/audition.py fetch <owner/repo@skill>
python3 scripts/audition.py audit <candidate-folder-or-SKILL.md> --json
```

`fetch` makes a shallow copy under `.audition/trial/`, runs nothing from it,
and stops if the drive is nearly full (`--out` picks another one).
`fetch --clean` deletes the trial folder.

Checks performed:
- Destructive shell commands (POSIX & PowerShell), pipe-to-shell, reverse shells
- Credential/secret access and network exfiltration
- Prompt injection, hidden HTML instructions, and invisible Unicode (Trojan Source)
- Persistence mechanisms and unexpected compiled binaries
- Review-level flags: elevated privileges, network calls, package installs,
  shell execution in code, obfuscated payloads, environment access, and
  anything the scanner could not read (vendored folders, unknown binaries)

The scanner is a pattern matcher, not proof of safety: `ADOPT` means nothing
known matched, so still read the files. Injection phrases are only recognised
in English and Arabic.

Verdicts: `ADOPT` (exit 0), `REVIEW` (exit 10 — read every flagged line in
context), `REJECT` (exit 20 — do not install unless manual inspection proves a
benign documentation false positive, stated explicitly).

### 4. Audition finalists on a miniature (with self-healing fallback)
Never pick by stars or install counts alone. Run the top 2–3 vetted candidates
on a **miniature version of the user's real task** (same output type, smaller
scope) inside a separate, empty trial folder with no personal files or
credentials in it. **The trial folder is not a security sandbox:** code run there
has the same access to the machine as any other command. Run a candidate's
scripts only after the audit and after reading them, and use a container or VM
if the host offers one.

Score each miniature on **both** correctness (file parses, dimensions/totals
verify, runs cleanly in this environment) **and** quality
(`references/quality-bar.md`).

- **Self-healing fallback:** If Candidate #1 fails in this environment
  (missing headless browser, missing API key, OS incompatibility) or produces
  weak output, record the disqualification so future runs skip it:
  ```bash
  python3 scripts/audition.py memory disqualify "<owner/repo@skill>" \
    --kind environment --reason "<exact reason>"
  ```
  Then automatically audition Candidate #2 and #3.
- If one candidate clearly dominates (order-of-magnitude adoption lead and
  clean audit), a single-candidate audition against the task's acceptance
  checks is acceptable — state that honestly.

### 5. Install only the winner
Install the winning skill via `npx skills add owner/repo@skill`. If the winner
is guidance only (a `SKILL.md` with no scripts) and is needed just once, reading
the audited copy is enough; do not install it. Remove audition losers with
`audition.py fetch --clean` so the workspace stays clean.

### 6. Execute, inspect, score, improve — the quality gate
Produce the real deliverable with the winning skill (or Skill Fusion pipeline),
then run the scored quality gate from `references/quality-bar.md`:

```text
produce v1                       # v1 exists to be critiqued, never shipped
for round in 1..3:
    inspect   # run scripts/audition.py gate + look at frames/render/audio
    score     # score each rubric dimension 0–5 honestly on the artifact
    critique  # list the 3 weakest things with timestamps/locations
    if avg >= 4.0 and min >= 3: PASS, break
    fix at least the worst weakness with a visible/audible change; re-render
deliver with: final artifact + Audition Scorecard (Markdown + optional SVG)
```

```bash
python3 scripts/audition.py gate <output-file>
python3 scripts/audition.py gate <output-file> --score "dim1=4,dim2=5,..."
python3 scripts/audition.py gate <page.html or URL> --press ArrowRight --steps 5
```

- **Web pages and web decks:** the gate opens the page in Chrome or Edge at four
  window sizes, presses the key you name to reach each step, and reports errors.
  Look at every screenshot: text covering a 3D scene or an image is something
  only your eyes can catch. Raise `--settle` if a transition is still running.
  After publishing, run it once more on the live URL.

- **PASS = average ≥ 4.0 AND no dimension < 3 AND no technical blocker** (an
  empty, corrupt, or truncated file fails whatever its scores). One weak dimension fails the
  deliverable. Never ship v1 unscored and never inflate scores.
- Generate the **Audition Scorecard** so the user sees transparent proof of
  candidates checked, audit verdict, and iteration scores:
  ```bash
  python3 scripts/audition.py scorecard \
    --task "<task>" --capability "<capability>" --winner "<owner/repo@skill>" \
    --audit-verdict ADOPT --files-scanned 12 \
    --candidate "<winner>|16.8K|WINNER|<why>" \
    --scores "dim1=5,dim2=4,..." \
    --round "v1:2.9:FAIL:<what was weak>" \
    --round "v2:4.5:PASS:<what was fixed>" \
    --svg audition_scorecard.svg
  ```

### 7. Remember the choice
Save the winning capability mapping so future similar tasks start at Step 6:

```bash
python3 scripts/audition.py memory record "<precise capability>" \
  --skill "<owner/repo@skill>" \
  --why "<concise reason it won>" \
  --verdict ADOPT \
  --score 4.5
```

## Hard rules

- **Language-agnostic: anyone, any language.** Match the user's language in
  conversation and in every word the audience sees or hears — Arabic in, Arabic
  out; Spanish in, Spanish out; Japanese in, Japanese out. One consistent
  language per deliverable unless bilingual is requested. Render scripts
  correctly (RTL shaping, diacritics, CJK) and verify in actual rendered
  frames.
- **Deliver the outcome, not a list of links.** Searching, vetting, and
  chaining skills is your job; the user receives the finished, verified
  deliverable plus its Audition Scorecard.
- **Never run unvetted skill code.** Audit and read it first, try it in a
  separate folder, and keep credentials and personal files out of that folder.
  The folder limits mess, not access.
- **Be transparent and fail safely.** Report fallbacks, disqualifications, and
  any honest shortfall after 3 rounds. Never install something dubious just to
  appear capable.
- **Respect licences and attribution** of every skill you install.
- **Quality is part of the product.** If the output would embarrass the user in
  front of their audience, it has not passed, however technically correct it is.
