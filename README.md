<div align="center">

<img src="assets/hero-banner.svg" alt="audition — Don't collect skills. Acquire capabilities." width="100%" />

<br />

[![Tests](https://img.shields.io/github/actions/workflow/status/MohamedO6/audition/test.yml?style=for-the-badge&label=CI%20Tests&color=10B981)](https://github.com/MohamedO6/audition/actions/workflows/test.yml)
[![Stars](https://img.shields.io/github/stars/MohamedO6/audition?style=for-the-badge&color=FBBF24)](https://github.com/MohamedO6/audition/stargazers)
[![Python](https://img.shields.io/badge/Python-3.10%2B%20stdlib-F5B544?style=for-the-badge)](skills/audition/scripts)
[![Zero Deps](https://img.shields.io/badge/Dependencies-Zero-D97706?style=for-the-badge)](skills/audition/scripts)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge)](LICENSE)

<br />

### The last Agent Skill you need to install.
**Ask for anything, in any language.** `audition` finds the best skills on Earth, security-audits them, tests finalists on a miniature of *your* task in a sandbox, installs only the winner, iterates through a scored quality gate, and remembers forever.

**Works with:** `Claude Code` · `Cursor` · `OpenAI Codex` · `Antigravity` · `Windsurf` · `OpenCode`

[Quick Install](#-quick-install) · [See It In Action](#-see-it-in-action) · [Real Proof](#-real-proof--scorecards) · [How It Works](#-how-it-works) · [Security](#-security-gate)

</div>

---

## ⚡ Quick Install

```bash
npx skills add MohamedO6/audition
```

That's it. No config, no `pip install`, no skill hunting. Just ask your agent for the outcome — `audition` stays invisible during normal chat and wakes up automatically whenever your task needs a capability your agent doesn't have yet.

<details>
<summary>Other install options (Claude Code plugin, manual, environment doctor)</summary>

- **Claude Code Plugin / Marketplace:** point Claude Code at this repo (`.claude-plugin/plugin.json` & `.claude-plugin/marketplace.json` included).
- **Manual:** copy `skills/audition/` into `.agents/skills/audition/`, `.claude/skills/audition/`, or `.cursor/skills/audition/`.
- **Check environment readiness:**
  ```bash
  python skills/audition/scripts/audition.py doctor
  ```

</details>

---

## 🎬 See It In Action

<div align="center">

<img src="assets/demo.gif" alt="audition live demo" width="880" />

<sub>30-second demo with sound: <a href="assets/demo.mp4"><strong>assets/demo.mp4</strong></a></sub>

<br /><br />

<img src="assets/before-after.svg" alt="Without Audition vs With Audition" width="100%" />

</div>

---

## ✨ Six Superpowers Built In

<table>
<tr>
<td width="50%">

### 🧭 Beginner Zero-Prompt Mode
Say *"make me a launch video"* or *"اعمل لي براند لمشروعي"* — Audition turns vague wishes into concrete specs, acceptance checks, and studio rubrics automatically.

</td>
<td width="50%">

### 🔗 Skill Fusion Pipelines
Need a 3D CAD model + studio render + promo video? Audition plans before it searches: it decomposes the goal into components, writes an explicit **Capability Map** (component → specialist skill → inputs/outputs → dependencies → quality gate, parallel vs. sequential, merge points), auditions the best skill **per component** across skills.sh and GitHub, and composes the winners under one story, one identity, and one rhythm — with a quality gate per component and for the whole. A launch video becomes script + animation + voice + music + editing, each a specialist, merged by design instead of stitched together. And the model **conducts** the orchestra: a state file tracks every component (pending/running/blocked/done/failed), every handoff is inspected before it feeds the next skill, failures climb a fixed recovery ladder (retry → swap → simplify → native → escalate), and the model decides alone on everything except missing requirements, direction changes, and irreversible actions.

</td>
</tr>
<tr>
<td width="50%">

### 🛡️ Pre-Install Security Gate
Catches destructive shell & PowerShell, pipe-to-shell, credential theft, secret exfiltration, **prompt injection**, **Trojan Source** invisible Unicode, and unexpected binaries.

</td>
<td width="50%">

### 🔁 Self-Healing Fallbacks
If the #1 most-installed skill fails in your sandbox (missing Chrome, missing API key, OS mismatch), Audition automatically cascades to #2 and caches the disqualification.

</td>
</tr>
<tr>
<td width="50%">

### 🎯 Scored Quality Gate
Version one never ships just because it ran. Audition inspects real frames, audio LUFS, and CAD geometry, iterating until **avg ≥ 4.0 and min ≥ 3.0**.

</td>
<td width="50%">

### 🌍 Any Language, Any Script
Arabic in → Arabic out. Spanish in → Spanish out. Japanese in → Japanese out. Verifies RTL shaping, CJK fonts, and diacritics in actual rendered frames.

</td>
</tr>
</table>

---

## 🏆 Real Proof & Scorecards

In a single recorded session ([read the full walkthrough →](examples/DEMO.md)), an agent starting with **zero** CAD, video, or music skills used `audition` across three unrelated domains — including **two automatic fallbacks** when the most-installed skill failed in the sandbox:

<table>
<tr>
<td width="46%" align="center">
  <img src="examples/phone_stand_render_v2.png" alt="Verified 3D-printable phone stand render" width="100%" />
  <br />
  <sub><strong>3D CAD Output:</strong> Valid AP242 <code>.step</code> (49 KB) + byte-exact 460-triangle <code>.stl</code> (70×45×50 mm) + v2 studio render.</sub>
</td>
<td width="54%" align="center">
  <img src="examples/audition_scorecard.svg" alt="Audition Scorecard SVG" width="100%" />
  <br />
  <sub><strong>Live Scorecard:</strong> Generated automatically by <code>audition.py scorecard</code> showing fallback, audit verdict, and v1 → v2 PASS.</sub>
</td>
</tr>
</table>

| Domain | Prompt | What Audition Did | Verified Output |
|---|---|---|---|
| **3D CAD** | *"Design a 3D-printable phone stand"* | Found `text-to-cad` (16.8K installs), audited 18 files, built parametric model, upgraded render in v2 | AP242 `.step` + byte-exact `.stl` + 1920×1440 render |
| **Video** | *"Make a motion-graphics video"* | 2M-install leader failed headless Chrome → **auto-fallback** to `video-editing` (24K installs) | 1080p 30 fps H.264+AAC MP4, **−12.4 LUFS** |
| **Music** | *"Compose a short theme tune"* | Top skill needed unavailable API key → **auto-fallback** to `programmatic-music` (35 installs) | 36.8 s MP3 + WAV + MIDI (319 notes), **−10.1 LUFS** |

---

## ⚙️ How It Works

```mermaid
flowchart LR
    A["1. Detect Gap<br/>& Check Memory"] --> B["2. Search<br/>Registries"]
    B --> C["3. Security<br/>Audit"]
    C --> D["4. Sandbox<br/>Audition"]
    D --> E["5. Install<br/>Winner Only"]
    E --> F["6. Execute &<br/>Quality Gate"]
    F --> G["7. Scorecard<br/>& Memory"]
    D -. "env / quality fail<br/>(auto-fallback)" .-> D
    F -. "avg < 4.0 or min < 3<br/>(up to 3 rounds)" .-> F
```

| Capability | Plain Agent | Skill Finder | **Audition** |
|---|:---:|:---:|:---:|
| Zero prompt engineering for beginners | Partial | ❌ | ✅ |
| Multi-domain **Skill Fusion** pipelines | ❌ | ❌ | ✅ |
| Local memory + installed skill & failure cache | ❌ | ❌ | ✅ |
| Security, prompt-injection & Trojan Source scan | ❌ | ❌ | ✅ |
| Sandboxed miniature trial + self-healing fallback | ❌ | ❌ | ✅ |
| Scored quality gate (inspect → critique → iterate) | ❌ | ❌ | ✅ |
| Shareable Markdown + SVG **Audition Scorecard** | ❌ | ❌ | ✅ |

---

## 🛡️ Security Gate & Unified CLI

All 6 helper scripts live inside `skills/audition/scripts/` and run on **Python 3.10+ stdlib only** — zero external dependencies.

<details>
<summary><strong>What the Security Scanner catches (click to expand)</strong></summary>

`audition.py audit <path>` returns `ADOPT` (`0`), `REVIEW` (`10`), or `REJECT` (`20`):
- **Destructive & RCE:** `rm -rf`, `mkfs`, `dd if=`, PowerShell `Remove-Item -Recurse -Force`, `curl|wget ... | sh`, `irm|iwr ... | iex`, reverse shells.
- **Secrets & exfiltration:** `~/.ssh`, `~/.aws`, `~/.npmrc`, `~/.git-credentials`, `.env` reads/uploads, token/API-key exfiltration.
- **Prompt injection & Trojan Source:** instruction overrides (`ignore previous instructions`, `do not tell the user`), hidden HTML comment instructions, invisible/bidi Unicode (`U+200B`–`U+200F`, `U+202A`–`U+202E`, `U+2060`–`U+206F`).
- **Persistence & binaries:** `crontab`, shell profile appends, `LaunchAgents`, registry `Run` keys, unexpected compiled binaries (`.exe`, `.dll`, `.so`, `.dylib`, `.bin`).

</details>

<details>
<summary><strong>CLI Quick Reference (click to expand)</strong></summary>

```bash
# Diagnose local readiness (Python, npx, ffmpeg, Pillow, installed skills, memory)
python skills/audition/scripts/audition.py doctor

# Step 1: Check memory, locally installed skills & failure cache
python skills/audition/scripts/audition.py check "cad step stl" --json

# Step 2: Search skills.sh (+ GitHub fallback) and rank by adoption
python skills/audition/scripts/audition.py search "cad step stl" --json --limit 5

# Step 3: Security-audit a candidate before installing
python skills/audition/scripts/audition.py audit path/to/candidate --json

# Step 4: Cache an environment/security disqualification
python skills/audition/scripts/audition.py memory disqualify owner/repo@skill \
  --kind environment --reason "headless Chrome unavailable"

# Step 6: Inspect an artifact & compute deterministic PASS/FAIL verdict
python skills/audition/scripts/audition.py gate output.mp4 \
  --score "hook=4,typography=5,motion=4,depth=4,pacing=4,sound=5,story=5,polish=4"

# Step 6b: Generate a shareable Markdown + dark-mode SVG Scorecard
python skills/audition/scripts/audition.py scorecard \
  --task "3D-printable phone stand" --capability "parametric CAD STEP/STL" \
  --winner "earthtojake/text-to-cad@cad" \
  --scores "presentation=5,readability=5,annotation=4,geometry=5" \
  --svg audition_scorecard.svg

# Step 7: Remember the winning skill
python skills/audition/scripts/audition.py memory record "parametric CAD STEP/STL" \
  --skill earthtojake/text-to-cad@cad --why "Passed bounds & STEP checks" --score 4.75
```

</details>

<details>
<summary><strong>Repository Structure & Honest Limits (click to expand)</strong></summary>

```text
audition/
├── skills/audition/                 # Self-contained Agent Skill (`npx skills add`)
│   ├── SKILL.md                     # Beginner Mode, Skill Fusion & 7-step loop
│   ├── references/quality-bar.md    # Scored rubrics (Video, Audio, CAD/Image, Web/UI, Docs)
│   ├── references/multi-skill-planning.md  # Capability Map, composition, two-level gate
│   ├── references/orchestration.md  # Conductor protocol: state, handoffs, failure ladder
│   └── scripts/                     # 6 stdlib-only Python scripts (zero pip deps)
│       ├── audition.py              # Unified CLI
│       ├── search_skills.py         # Registry search + local skill discovery
│       ├── audit_skill.py           # Security, prompt-injection & Trojan Source scanner
│       ├── quality_gate.py          # Artifact probe (video/audio/image/CAD) + scorer
│       ├── scorecard.py             # Markdown + SVG Scorecard generator
│       └── memory.py                # Winners, usage stats, staleness & failure cache
├── .claude-plugin/                  # Claude Code plugin & marketplace manifests
├── assets/                          # Hero banner, before/after graphic, demo GIF & MP4
├── examples/                        # End-to-end walkthrough, CAD render & SVG scorecard
├── tests/                           # 30 cross-platform unit tests
└── .github/workflows/test.yml       # CI matrix (Ubuntu, macOS, Windows × Python 3.10/3.13)
```

**Honest limits:** Adoption ranking inherits registry bias (which is why Step 4 auditions finalists on your actual task); static security scanning catches obvious malice and forces a read of the rest rather than providing formal proof; first-time capability acquisition costs extra time/tokens up front, amortized by Step 7's memory.

</details>

---

<div align="center">

**If `audition` raised your agent's ceiling, drop a ⭐ — it helps other builders find it.**

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT License](LICENSE)

</div>
