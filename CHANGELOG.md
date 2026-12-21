# Changelog

All notable changes to **audition** are documented here.

## [1.0.0] - 2026-12-22

### Added
- **Beginner Zero-Prompt Mode & Skill Fusion** in `skills/audition/SKILL.md`:
  automatically translates plain-language wishes into capability specs and
  decomposes multi-domain goals into chained skill pipelines.
- **Unified CLI (`skills/audition/scripts/audition.py`)**: single entry point
  with `doctor`, `check`, `search`, `audit`, `gate`, `scorecard`, and `memory`
  subcommands.
- **Shareable Audition Scorecards (`skills/audition/scripts/scorecard.py`)**:
  generates both Markdown summaries and crisp dark-mode SVG scorecards (stdlib
  only), with a live sample at `examples/audition_scorecard.svg`.
- **Self-healing fallback & disqualification cache (`memory.py`)**: remembers
  both winning skills (with usage counts & 90-day staleness checks) and
  environment/security disqualifications so failed skills are skipped next time.
- **Stronger security scanner (`audit_skill.py`)**: detects prompt injection,
  hidden HTML instructions, invisible Unicode / Trojan Source, PowerShell
  destructive & pipe-to-`iex`, reverse shells, persistence, and unexpected
  binary executables.
- **Deterministic rubric scorer & CAD validation (`quality_gate.py`)**:
  `--score`, `--json`, per-type critique templates, and stdlib STEP/STL
  verification.
- **Web / UI / App rubric** in `skills/audition/references/quality-bar.md`.
- **Cross-platform GitHub Actions CI** (`.github/workflows/test.yml`) across
  Ubuntu, macOS, and Windows on Python 3.10 and 3.13, plus `CONTRIBUTING.md`.

### Fixed
- **Critical packaging fix:** moved all scripts into `skills/audition/scripts/`
  so `npx skills add MohamedO6/audition` bundles every script referenced by
  `SKILL.md`.
- **Security fix:** replaced `eval()` frame-rate parsing in `quality_gate.py`
  with safe `fractions.Fraction`.
- **Image inspection bug:** static images no longer trigger false `"NO AUDIO
  TRACK"` flags or redundant contact-sheet extraction.
- **Cross-platform search fix:** resolved `npx` via `shutil.which` (Windows
  `npx.cmd`), stripped ANSI codes, handled singular `1 install`, and
  deduplicated candidates.
- **Language-agnostic rubric fix:** removed hardcoded `(English)` voiceover
  wording from `quality-bar.md`.

## [0.1.0] - 2026-12-21

- Initial release of `audition` meta-skill, `search_skills.py`,
  `audit_skill.py`, `quality_gate.py`, `quality-bar.md`, and end-to-end demo.
