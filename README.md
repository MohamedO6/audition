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
Audition is an agent skill that reads candidate skills in full, scans them for
dangerous code, tries the best one on a small version of your request, and scores
the result before you get it. You ask for the result, in any language.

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

## Finding the right skill

Most skill search shows you names and install counts. Audition's `scout` command
searches skills.sh and GitHub with several phrasings at once, reads about 16 skills
from start to finish, drops copies, scans the finalists, and prints three. That
reading happens in a script, so it costs your agent about 300 tokens instead of roughly 50,000.

```text
$ audition.py scout "3d printable cad step stl" "parametric cad model" "openscad design"
1. earthtojake/text-to-cad@cad | fit 75% | 17K installs | scan REVIEW | 3.8K tokens
   Designs and edits 3D CAD - parametric parts, assemblies, mechanisms and 2D cut profiles…
   flags: install step x1
2. …
```

We compared it with `npx skills find`, the search behind Vercel's popular
[`find-skills`](https://github.com/vercel-labs/skills), on 12 tasks that were not used
to tune it (28 December 2026):

| | `npx skills find` | `scout` |
|---|---|---|
| Top-3 results that do the job | 18 of 36 | **25 of 36** |
| First result does the job | 7 of 12 | **10 of 12** |
| Text the agent has to read | about 1,800 tokens | **about 290 tokens** |
| Median time | 8.8 s | 7.6 s |

Read this as a small test, not a verdict. Claude graded the 60 results from their
descriptions without seeing which tool found them, `scout` got three phrasings where
`find` got one, and registries change daily. `find-skills` also tells the agent to
check results further, which this does not measure.
[Run it yourself](benchmarks/discovery.py).

| | `find-skills` | Audition |
|---|---|---|
| Searches | skills.sh | skills.sh and GitHub |
| Chooses by | Installs, stars, source, audit status | What each skill says in full, then popularity |
| Lesser-known skills | Told to be cautious under 100 installs | Places kept for them, and marked |
| Security check | Audit status on skills.sh, and suggests the user reviews the source | Scans the files locally, then the agent reads them |
| Notices missing API keys and programs | No | Yes, by name |
| Tries the skill on your task | No | Yes |
| Checks the final result | No | Yes, scored |
| Remembers what worked or failed | No | Yes, per project or everywhere |

If you only want to look up a skill, `find-skills` is simpler and is enough.

## How it works

```mermaid
flowchart LR
    A[Check memory] --> B[Scout:<br/>search and read] --> C[Security scan] --> D[Try on a<br/>small task] --> E[Make it] --> F[Quality gate] --> G[Remember]
    D -. "fails: next candidate" .-> D
    F -. "weak: improve, up to 3 rounds" .-> F
```

1. **Check memory.** A skill that already won a similar task is reused. One that failed here is skipped.
2. **Scout.** Candidates are read in full and ranked by how well they fit, with popularity as a tie-breaker.
3. **Scan.** Finalists are checked before anything is installed or run.
4. **Try.** The best one does a small version of your task. The next is tried only if the first is weak. For high-stakes work, two or three compete.
5. **Deliver.** The result is inspected and scored. It passes at an average of 4 out of 5 with nothing below 3. A corrupt or empty file fails whatever its score.

Audition asks before it installs a skill for good. Bigger requests are split up: a
launch video can use one skill each for script, animation, voice and music, with a
check at every handoff. See [jobs that need several skills](skills/audition/references/multi-skill.md).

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
- **Memory belongs to the project.** It lives in `.audition/memory.json`. Choices saved
  with `--global` go in `~/.audition/` and are shared by your projects.
- **Your search words leave your machine.** They go to skills.sh and GitHub, so the
  agent is told to keep private names out of them.
- **It costs less than it did, not nothing.** Version 2 loads less than half the
  instructions of version 1, but trying a skill still takes time and tokens.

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

They need Python 3.10+ and nothing else. Installing a skill needs Node.js for `npx`,
`fetch` needs Git, media checks use FFmpeg, and web page checks use Chrome or Edge.

```bash
# Diagnose local readiness (Python, npx, ffmpeg, Pillow, installed skills, memory)
python skills/audition/scripts/audition.py doctor

# Step 1: Check memory, locally installed skills & failure cache
python skills/audition/scripts/audition.py check "cad step stl" --json

# Step 2: Search, read, compare and scan candidates, and print a shortlist
python skills/audition/scripts/audition.py scout "cad step stl" "parametric cad model"

# Step 3: Security-audit any skill folder, or download one without installing it
python skills/audition/scripts/audition.py audit path/to/candidate
python skills/audition/scripts/audition.py fetch owner/repo@skill

# Step 4: Cache an environment/security disqualification
python skills/audition/scripts/audition.py memory disqualify owner/repo@skill \
  --kind environment --reason "headless Chrome unavailable"

# Step 5: Print what good looks like for video, audio, 3d, web, slides or docs
python skills/audition/scripts/audition.py rubric video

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
