<p align="center">
  <img src="assets/hero.png" alt="audition. Don't collect skills. Acquire capabilities. A cast list from one recorded session: hyperframes-cli (2.0M installs) was cut for video-editing (24K), elevenlabs music (22.4K) was cut for programmatic-music (35), and text-to-cad (16.8K) got the phone stand." width="100%">
</p>

<p align="center">
  <a href="https://github.com/MohamedO6/audition/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/MohamedO6/audition/test.yml?branch=main&label=tests&color=F5B544&labelColor=0B0A0D" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-F5B544?labelColor=0B0A0D" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/dependencies-none-F5B544?labelColor=0B0A0D" alt="No dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-F5B544?labelColor=0B0A0D" alt="MIT license"></a>
</p>

**The most-installed skill is not always the one that works on your machine.**
Audition is an agent skill that finds candidates for a task, scans them for
dangerous code, tries the best ones on a small version of your request, and
installs only the winner. You ask for the result, in any language.

```bash
npx skills add MohamedO6/audition
```

Works with Claude Code, Cursor, OpenAI Codex, Antigravity, Windsurf and OpenCode.

## See it work

<p align="center">
  <img src="assets/demo.webp" alt="Demo: an agent acquires skills to make a phone stand, a film and a song" width="880"><br>
  <sub><a href="assets/demo.mp4">Watch with sound (30 seconds)</a></sub>
</p>

One recorded session, three requests, no CAD, video or music skills to start with.
In two of the three, the most popular skill could not run, so the next one was tried.

| You ask for | Tried first | Got the part | You receive |
|---|---|---|---|
| A 3D-printable phone stand | `text-to-cad`, 16.8K installs | `text-to-cad` | STEP and STL files, plus a render |
| A motion-graphics video | `hyperframes-cli`, 2.0M installs. Its headless Chrome would not start | `video-editing`, 24K installs | 26 s of 1080p video with sound |
| A short theme tune | `elevenlabs/skills@music`, 22.4K installs. It needs an API key | `programmatic-music`, 35 installs | 36.8 s of music |

<table>
<tr>
<td width="46%"><img src="examples/phone_stand_render_v2.png" alt="Render of the phone stand, 70 by 45 by 50 mm"></td>
<td width="54%"><img src="examples/audition_scorecard.svg" alt="Scorecard for the video task: candidates tried, audit result and quality scores"></td>
</tr>
<tr>
<td>The phone stand, rendered from the STL file.</td>
<td>The scorecard for the video. You get one with each result.</td>
</tr>
</table>

[Read the full walkthrough](examples/DEMO.md), including what it does not prove.

## How it works

```mermaid
flowchart LR
    A[Check memory] --> B[Search] --> C[Security scan] --> D[Try on a<br/>small task] --> E[Install<br/>the winner] --> F[Quality gate] --> G[Remember]
    D -. "fails: next candidate" .-> D
    F -. "weak: improve, up to 3 rounds" .-> F
```

1. **Check memory.** A skill that already won a similar task is reused. One that failed here is skipped.
2. **Search.** Candidates come from [skills.sh](https://skills.sh), with GitHub as a second source.
3. **Scan.** Every candidate is checked before anything is installed or run.
4. **Try.** Finalists do a small version of your task in a clean folder.
5. **Deliver.** The result is inspected and scored. It passes at an average of 4 out of 5 with nothing below 3. A corrupt or empty file fails whatever its score.

Bigger requests are split up. A launch video can use one skill each for script,
animation, voice and music, with a check at every handoff.
See [planning](skills/audition/references/multi-skill-planning.md) and
[orchestration](skills/audition/references/orchestration.md).

## Security scan

A skill runs with your agent's permissions, so each one gets a verdict first.

| Verdict | Meaning | Examples |
|---|---|---|
| `REJECT` | Do not install | `rm -rf`, `curl … \| sh`, reading SSH keys, "ignore previous instructions", hidden Unicode, executables |
| `REVIEW` | Read the flagged lines first | Package installs, network calls, `sudo`, folders the scanner skipped |
| `ADOPT` | No known pattern matched | Clean files, still worth reading |

The scanner matches known patterns. It can miss new attacks, and it can reject a
harmless file that only mentions a dangerous command. `ADOPT` is not proof that a
skill is safe, so the agent is still told to read it.

## Good to know

- **The agent follows the process; it is not enforced.** The scripts search, scan,
  inspect and remember. Trying candidates and scoring quality are the agent's work.
- **The trial folder is not a security sandbox.** It keeps your files out of the
  way, but code in it runs on your machine.
- **Memory belongs to the project.** It lives in `.audition/memory.json`.
- **The first run is slower.** Trying skills costs time and tokens.

<details>
<summary><strong>Other ways to install</strong></summary>

- **Claude Code plugin:** point Claude Code at this repository. The manifests are in `.claude-plugin/`.
- **Manual:** copy `skills/audition/` into `.agents/skills/`, `.claude/skills/` or `.cursor/skills/`.

Then check your setup:

```bash
python skills/audition/scripts/audition.py doctor
```

</details>

<details>
<summary><strong>Use the scripts yourself</strong></summary>

They need Python 3.10+ and nothing else. Search also needs Node.js for `npx`,
`fetch` needs Git, media checks use FFmpeg, and web page checks use Chrome or Edge.

```bash
# Diagnose local readiness (Python, npx, ffmpeg, Pillow, installed skills, memory)
python skills/audition/scripts/audition.py doctor

# Step 1: Check memory, locally installed skills & failure cache
python skills/audition/scripts/audition.py check "cad step stl" --json

# Step 2: Search skills.sh (+ GitHub fallback)
python skills/audition/scripts/audition.py search "cad step stl" --json --limit 5

# Step 3: Download a candidate without installing it, then security-audit it
python skills/audition/scripts/audition.py fetch owner/repo@skill
python skills/audition/scripts/audition.py audit path/to/candidate --json

# Step 4: Cache an environment/security disqualification
python skills/audition/scripts/audition.py memory disqualify owner/repo@skill \
  --kind environment --reason "headless Chrome unavailable"

# Step 6: Inspect an artifact & compute deterministic PASS/FAIL verdict
python skills/audition/scripts/audition.py gate output.mp4 \
  --score "hook=4,typography=5,motion=4,depth=4,pacing=4,sound=5,story=5,polish=4"

# Step 6: Photograph a web deck at real window sizes, one step at a time
python skills/audition/scripts/audition.py gate deck.html --press ArrowRight --steps 5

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

## Contributing

[Contributing guide](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
