# Changelog

All notable changes to **audition** are documented here.

## [2.0.0] - 2026-12-28

A better way to find skills, for far fewer tokens.

### Added
- **`scout` command:** searches skills.sh and GitHub with up to four phrasings at once,
  reads about 16 skills in full, drops copies, scans the finalists, and prints a
  shortlist of three in about 300 tokens. It ranks by how well a skill's own text fits
  the task, keeps places for lesser-known skills, and names the API keys, programs and
  MCP servers a skill mentions that may be missing.
- **`rubric` command:** prints the scoring rules for one kind of output, so the agent
  no longer reads all of them.
- **Shared memory:** `memory record --global` and `memory disqualify --global` are
  remembered across projects, in `~/.audition/memory.json`.
- Three job sizes (quick, standard, showpiece), so small jobs skip the full process.
- `benchmarks/discovery.py`, which compares `scout` with `npx skills find`.

### Changed
- **`SKILL.md` is less than half its former size**, and the two planning guides are now
  one short file, `references/multi-skill.md`.
- The second candidate is tried only if the first is weak, except for showpieces.
- The agent asks before installing a skill for good, and scans the installed copy,
  because installing downloads it again.
- `audit` and `check` print less. Review notes stop after three of a kind (`--all` for
  the rest). Reasons for a `REJECT` are always printed in full.
- The security scan is faster, with the same findings.
- Finding skills no longer needs Node.js.

### Removed
- `references/multi-skill-planning.md` and `references/orchestration.md`.

## [1.2.1] - 2026-12-25

### Changed
- `SKILL.md` now says what the README already said: the trial folder is not a
  security sandbox. It no longer claims to prove skills safe or to remember forever.
- Plainer wording in `SKILL.md` and the plugin descriptions.
- The README demo is a sharper animated WebP, 2.1 MB instead of 5.4 MB.

## [1.2.0] - 2026-12-24

Fixes found while using Audition to build a real 3D web presentation.

### Added
- **Web pages in the quality gate:** `gate page.html` (or a URL) opens the page in
  Chrome, Chromium, or Edge at four window sizes and reports uncaught errors,
  failed requests, and sideways overflow. `--press ArrowRight --steps N` walks
  through a deck. Before this, HTML was only checked for not being empty.
- **`fetch` command:** downloads a candidate for reading and auditing without
  installing it, and refuses when the drive is nearly full. `fetch --clean`
  removes the downloads.
- Slides rubric in `quality-bar.md`, and rules for working from a user's source file.
- `search` marks skills that already failed in this project.

### Fixed
- Scripts crashed on Windows when Arabic or other non-Latin text was printed to a pipe.
- The security scan took minutes on repositories with many minified files.
- `process.env` no longer counts as reading a `.env` file, and tool names such as
  `web_fetch` no longer count as sending secrets.
- `REJECT` findings are listed first; they could be buried under review notes.
- Searching both sources kept only one skill per skills.sh repository.
- Truncated PDF files passed the gate.
- Running the scripts inside the skill's own folder now warns that memory would be
  stored there.

## [1.1.1] - 2026-12-23

### Fixed
- `npx skills add MohamedO6/audition` failed with "No valid skills found" because
  the description in `SKILL.md` was not valid YAML. Affected 1.0.0 and 1.1.0.

## [1.1.0] - 2026-12-23

### Added
- **GitHub as a second search source:** `search --source skills.sh|github|all`.
  GitHub is also searched when skills.sh returns few results. Set `GITHUB_TOKEN`
  for higher rate limits.
- **Multi-skill planning** (`references/multi-skill-planning.md`): split a large
  request into components, map each one to a skill, and check every part.
- **Orchestration protocol** (`references/orchestration.md`): track the state of
  each component, inspect handoffs, and follow fixed steps when one fails.

### Changed
- New README and banner built around the recorded session. The limits are stated
  plainly: the trial folder is not a security sandbox, and memory is per project.

### Fixed
- **Security scanner bypasses:** `rm` flags in any order or long form,
  commands split across lines, home-directory `rmtree`, quoted `.ssh`/`.aws`
  paths, UTF-16 files, reworded and Arabic prompt injection, and Unicode tag
  characters are now caught. Files with no or unknown extensions are scanned,
  and skipped folders such as `node_modules` are reported as `REVIEW`.
- **Security scanner false positives:** emoji sequences, Persian/Indic joiners,
  and direction marks in right-to-left text no longer cause `REJECT`.
- **Memory matching:** common words no longer match unrelated capabilities,
  non-Latin capability names can be found, and `skip_search` requires a strong
  match that is neither stale nor disqualified.
- **Quality gate:** empty, corrupt, or truncated files fail regardless of the
  scores given. Undecodable images no longer crash the inspector.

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
