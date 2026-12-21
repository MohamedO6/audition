<div align="center">

# audition

### The last skill you need to install — **Don't collect skills. Acquire capabilities.**

[![Tests](https://github.com/MohamedO6/audition/actions/workflows/test.yml/badge.svg)](https://github.com/MohamedO6/audition/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B%20stdlib-3776AB.svg)](skills/audition/scripts)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-v1.0-10B981.svg)](skills/audition/SKILL.md)

**One meta-skill for Claude Code, Cursor, Codex, Antigravity, Windsurf, and any Agent Skills host.**

[Install](#install) · [What Makes It Different](#what-makes-audition-different) · [How It Works](#how-it-works) · [Real Proof](#real-proof) · [Scorecards](#shareable-audition-scorecards) · [Security](#security-gate)

</div>

---

Every AI coding agent hits a wall the moment you ask for something outside the skills you manually installed — a 3D-printable CAD part (`.step`/`.stl`), a 1080p motion-graphics video, a mastered music track, a checked financial model, or a multi-step brand launch.

And if you're a beginner, you shouldn't have to know which skills exist, how to audit them for prompt injection, how to test them, or how to write expert prompts.

**`audition` teaches your agent how to learn.** You just ask for what you want — **in any language** — and your agent automatically finds the best existing skills in the world, security-audits them, tries the finalists on a miniature of your actual task in a sandbox, chains multiple skills when needed (**Skill Fusion**), installs only the winners, verifies the output through a scored quality gate, delivers a shareable **Audition Scorecard**, and remembers what worked (and what failed) forever.

<div align="center">

![audition demo](assets/demo.gif)

*30-second demo with sound: [assets/demo.mp4](assets/demo.mp4)*

</div>

---

## Install

```bash
npx skills add MohamedO6/audition
```

Then just ask for the outcome. `audition` stays invisible during everyday chat and simple edits, and activates automatically whenever your request needs a capability your agent doesn't have yet.

<details>
<summary><strong>Other installation methods (Claude Code plugin, manual, environment check)</strong></summary>

- **Claude Code plugin / marketplace:** point Claude Code at this repo (`.claude-plugin/marketplace.json` and `.claude-plugin/plugin.json` are included).
- **Manual:** copy `skills/audition/` into your host's skills folder (`.agents/skills/audition/`, `.claude/skills/audition/`, `.cursor/skills/audition/`, or `~/.claude/skills/audition/`).
- **Check your setup anytime:**
  ```bash
  python skills/audition/scripts/audition.py doctor
  ```
- **Zero Python dependencies:** all 6 bundled scripts use Python 3.10+ stdlib only. `npx` is used for `skills.sh` search; `ffmpeg` and `Pillow` are optional extras for video/audio contact sheets and loudness probes.

</details>

---

## What Makes Audition Different

- **Zero-Prompt Beginner Mode:** Say *"make me a launch video for my app"* or *"اعمل لي براند كامل لمشروعي"* — Audition translates plain wishes into concrete capability specs, acceptance checks, and studio-grade rubrics automatically.
- **Skill Fusion (Multi-Domain Pipelines):** Need a 3D CAD part + studio product render + promo video? Audition decomposes the request into an ordered capability pipeline, auditions the best skill for each stage, and chains them together.
- **Self-Healing Fallback + Failure Memory:** When the #1 most-installed skill fails in your environment (missing headless Chrome, missing API key, OS mismatch), Audition automatically cascades to Candidate #2, records the disqualification so it never wastes time twice, and delivers.
- **Pre-Install Security & Prompt-Injection Audit:** Nothing installs unread — catches destructive shell/PowerShell, pipe-to-shell, secret exfiltration, prompt injection, hidden HTML instructions, Trojan Source invisible Unicode, and unexpected binaries.
- **Scored Quality Gate + Shareable Scorecards:** Version one never ships just because it ran. Audition inspects the actual rendered artifact, iterates until `avg ≥ 4.0` and `min ≥ 3.0`, and outputs a crisp **Markdown + SVG Audition Scorecard**.
- **Any Language, Any Script:** Arabic in → Arabic out; Spanish in → Spanish out; Japanese in → Japanese out — with verified RTL/CJK/diacritic rendering.

---

## How It Works

```mermaid
flowchart LR
    A["1. Detect Gap<br/>& Check Memory"] --> B["2. Search<br/>Registries"]
    B --> C["3. Security<br/>Audit"]
    C --> D["4. Sandbox<br/>Audition"]
    D --> E["5. Install<br/>Winner Only"]
    E --> F["6. Execute &<br/>Quality Gate"]
    F --> G["7. Scorecard<br/>& Memory"]
    D -. "env / quality fail<br/>(self-healing fallback)" .-> D
    F -. "avg < 4.0 or min < 3<br/>(up to 3 rounds)" .-> F
```

| Capability | Plain Agent | Skill Finder | **Audition** |
|---|:---:|:---:|:---:|
| Beginner-friendly — zero prompt engineering | Partial | ❌ | ✅ |
| Decomposes multi-domain goals (**Skill Fusion**) | ❌ | ❌ | ✅ |
| Checks local memory, installed skills & failure cache | ❌ | ❌ | ✅ |
| Pre-install security, prompt-injection & Trojan Source scan | ❌ | ❌ | ✅ |
| Sandboxed miniature audition with self-healing fallbacks | ❌ | ❌ | ✅ |
| Scored quality gate (inspect → critique → iterate) | ❌ | ❌ | ✅ |
| Shareable Markdown + SVG **Audition Scorecard** | ❌ | ❌ | ✅ |
| Any language, any script (RTL, CJK, diacritics) | Partial | ❌ | ✅ |

---

## Shareable Audition Scorecards

Every completed run can emit a transparent **Audition Scorecard** (Markdown for chat/PRs + standalone dark-mode SVG) showing the candidates tested, why losers were dropped, the security audit verdict, and the quality-gate iteration loop:

<div align="center">

![Audition Scorecard example](examples/audition_scorecard.svg)

</div>

---

## Real Proof

In a single recorded session ([examples/DEMO.md](examples/DEMO.md)), an agent starting with zero CAD, video, or music skills used `audition` across three unrelated domains — including **two real automatic fallbacks** when the top-installed candidate failed in the sandbox:

| Domain | Request | What Happened | Verified Output |
|---|---|---|---|
| **3D CAD** | *"Design me a phone stand I can 3D-print"* | Found `text-to-cad` (16.8K installs), audited, built parametric model, re-rendered through v2 quality gate | Valid AP242 `.step` (49 KB), byte-exact 460-triangle `.stl` (70×45×50 mm, 35,225 mm³), studio render |
| **Motion Video** | *"Make a motion-graphics video about this idea"* | 2M-install leader (`hyperframes`) failed headless Chrome → self-healing fallback to `video-editing` | 1080p 30 fps H.264+AAC MP4, mixed audio at **−12.4 LUFS** / −0.7 dB true peak |
| **Music** | *"Compose a short theme tune"* | Top candidate needed unavailable API key → fell back to `programmatic-music` (35 installs) | 36.8 s MP3 + WAV + MIDI (319 note events), **−10.1 LUFS**, −1.3 dB true peak |

<div align="center">

<img src="examples/phone_stand_render_v2.png" alt="Phone stand CAD render produced via audition" width="640" />

*Studio product render of the verified 3D-printable phone stand produced after the v2 quality gate ([full walkthrough](examples/DEMO.md)).*

</div>

---

## Security Gate

Skills are instructions and scripts that run with your agent's permissions. `audition.py audit` runs before any install or execution and returns `ADOPT` (exit `0`), `REVIEW` (exit `10`), or `REJECT` (exit `20`):

- **Destructive & RCE:** `rm -rf`, `mkfs`, `dd if=`, PowerShell `Remove-Item -Recurse -Force`, `curl|wget ... | sh`, `irm|iwr ... | iex`, reverse shells.
- **Secrets & exfiltration:** `~/.ssh`, `~/.aws`, `~/.npmrc`, `~/.git-credentials`, `.env` reads/uploads, token/API-key exfiltration.
- **Prompt injection & Trojan Source:** instruction overrides (`ignore previous instructions`, `do not tell the user`), hidden HTML comment instructions, and invisible/bidi Unicode characters (`U+200B`–`U+200F`, `U+202A`–`U+202E`, `U+2060`–`U+206F`).
- **Persistence & binaries:** `crontab`, shell profile appends, `LaunchAgents`, registry `Run` keys, and unexpected compiled executables (`.exe`, `.dll`, `.so`, `.dylib`, `.bin`).

---

## Unified CLI Quick Reference (zero dependencies, Python stdlib)

```bash
# Check environment readiness (Python, npx, ffmpeg, Pillow, installed skills, memory)
python skills/audition/scripts/audition.py doctor

# Step 1: Check memory, installed skills, and disqualification cache in one call
python skills/audition/scripts/audition.py check "cad step stl" --json

# Step 2: Search skills.sh and rank by installs
python skills/audition/scripts/audition.py search "cad step stl" --json --limit 5

# Step 3: Security-audit a candidate folder before installing
python skills/audition/scripts/audition.py audit path/to/candidate-skill --json

# Step 4: Disqualify a candidate that failed environment/security checks
python skills/audition/scripts/audition.py memory disqualify owner/repo@skill \
  --kind environment --reason "headless Chrome unavailable"

# Step 6: Inspect an artifact & compute deterministic rubric PASS/FAIL
python skills/audition/scripts/audition.py gate output.mp4
python skills/audition/scripts/audition.py gate output.mp4 \
  --score "hook=4,typography=5,motion=4,depth=4,pacing=4,sound=4,story=5,polish=4"

# Step 6b: Generate a shareable Markdown + SVG Audition Scorecard
python skills/audition/scripts/audition.py scorecard \
  --task "3D-printable phone stand" --capability "parametric CAD STEP/STL" \
  --winner "earthtojake/text-to-cad@cad" --scores "presentation=5,readability=5,annotation=4,geometry=5" \
  --svg audition_scorecard.svg

# Step 7: Remember the winning skill for future tasks
python skills/audition/scripts/audition.py memory record "parametric CAD STEP/STL" \
  --skill earthtojake/text-to-cad@cad --why "Passed bounds & STEP checks" --score 4.75
```

---

## Repository Structure

```text
audition/
├── skills/audition/                 # Self-contained Agent Skill (installed by `npx skills add`)
│   ├── SKILL.md                     # Beginner Mode, Skill Fusion, 7-step Audition loop
│   ├── references/
│   │   └── quality-bar.md           # Per-type rubrics (Video, Audio, CAD/Image, Web/UI, Docs)
│   └── scripts/                     # Bundled stdlib-only helper scripts (zero pip deps)
│       ├── audition.py              # Unified CLI (`doctor`, `check`, `search`, `audit`, `gate`, `scorecard`, `memory`)
│       ├── search_skills.py         # Registry search, ANSI-safe parsing, local skill discovery
│       ├── audit_skill.py           # Pre-install security, prompt-injection & Trojan Source scanner
│       ├── quality_gate.py          # Artifact inspector (video/audio/image/CAD) + deterministic scorer
│       ├── scorecard.py             # Shareable Markdown + dark-mode SVG Audition Scorecard generator
│       └── memory.py                # Persistent winners, usage stats, staleness & disqualification cache
├── .claude-plugin/                  # Claude Code plugin & marketplace manifests
├── examples/                        # End-to-end walkthrough, verified render & SVG scorecard
├── assets/                          # Demo GIF & MP4
├── tests/                           # Cross-platform unit test suite
└── .github/workflows/test.yml       # CI matrix (Ubuntu, macOS, Windows × Python 3.10/3.13)
```

---

## Honest Limits

- **Adoption ≠ perfection:** install counts inherit registry bias; that is why Step 4 auditions finalists on a miniature of your actual task.
- **Static security scan ≠ formal proof:** `audit_skill.py` catches obvious malice, injection, and hidden Unicode, and forces a human/agent read of everything else — always review `REVIEW` findings in context.
- **Up-front cost:** acquiring a brand-new capability takes extra time and tokens on the first run; Step 7's memory ensures you only pay that cost once per capability.

---

## Contributing & License

Contributions are welcome — new rubric types, sharper security patterns, registry adapters, and end-to-end examples. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

Licensed under the [MIT License](LICENSE).
