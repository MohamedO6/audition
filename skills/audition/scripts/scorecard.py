#!/usr/bin/env python3
"""Generate shareable Audition Scorecards (Markdown + crisp dark-mode SVG).

Every audition run produces transparent proof of what happened:
  - which candidates were searched and why losers were dropped
  - security audit verdict & files scanned
  - quality-gate score progression (v1 -> v2 -> PASS) with per-dimension bars

Zero external dependencies (Python stdlib only).

Usage:
    python3 scorecard.py \\
      --task "3D-printable phone stand (STEP + STL + render)" \\
      --capability "parametric CAD exported as valid STEP/STL" \\
      --winner "earthtojake/text-to-cad@cad" \\
      --audit-verdict REVIEW --files-scanned 18 \\
      --candidate "earthtojake/text-to-cad@cad|16.8K|WINNER|Valid AP242 STEP + byte-exact STL" \\
      --candidate "baratilab/mechanical-engineering-skills@parametric-part-cad|245|SKIPPED|70x lower adoption" \\
      --scores "presentation=5,readability=5,annotation=4,geometry=5" \\
      --round "v1:2.8:FAIL:Flat grey mesh render" \\
      --round "v2:4.75:PASS:Studio lighting, phone prop, measured chips" \\
      --svg examples/audition_scorecard.svg
"""
import argparse
from html import escape
import json
import os
import sys

from _console import use_utf8


def parse_candidate(spec):
    parts = [p.strip() for p in spec.split("|")]
    while len(parts) < 4:
        parts.append("")
    return {
        "id": parts[0],
        "installs": parts[1] or "—",
        "status": (parts[2] or "TESTED").upper(),
        "note": parts[3],
    }


def parse_round(spec):
    parts = [p.strip() for p in spec.split(":", 3)]
    while len(parts) < 4:
        parts.append("")
    return {
        "label": parts[0] or "v1",
        "avg": parts[1] or "—",
        "verdict": (parts[2] or "FAIL").upper(),
        "note": parts[3],
    }


def parse_scores(spec):
    scores = {}
    if not spec:
        return scores
    for pair in spec.split(","):
        pair = pair.strip()
        if not pair or "=" not in pair:
            continue
        k, _, v = pair.partition("=")
        scores[k.strip()] = float(v.strip())
    return scores


def compute_summary(scores):
    if not scores:
        return {"avg": 0.0, "min": 0.0, "verdict": "UNSCORED"}
    vals = list(scores.values())
    avg = round(sum(vals) / len(vals), 2)
    mn = round(min(vals), 2)
    verdict = "PASS" if (avg >= 4.0 and mn >= 3.0) else "FAIL"
    return {"avg": avg, "min": mn, "verdict": verdict}


def render_markdown(payload):
    summary = payload["summary"]
    lines = [
        f"### Audition Scorecard — {payload['task']}",
        "",
        f"- **Capability:** `{payload['capability']}`",
        f"- **Winner:** `{payload['winner']}`",
        f"- **Security Audit:** `{payload['audit_verdict']}` ({payload['files_scanned']} files scanned)",
        f"- **Quality Gate:** **{summary['verdict']}** (avg `{summary['avg']}/5`, min `{summary['min']}/5`)",
    ]
    if payload["candidates"]:
        lines += [
            "",
            "| Candidate | Installs | Outcome | Notes |",
            "|---|---:|---|---|",
        ]
        for c in payload["candidates"]:
            lines.append(
                f"| `{c['id']}` | {c['installs']} | **{c['status']}** | {c['note']} |"
            )
    if payload["scores"]:
        lines += ["", "**Dimension Scores:** " + " · ".join(
            f"{k} `{v:g}/5`" for k, v in payload["scores"].items()
        )]
    if payload["rounds"]:
        lines += ["", "**Iteration History:**"]
        for r in payload["rounds"]:
            lines.append(f"- **{r['label']}** (`{r['avg']}/5` — **{r['verdict']}**): {r['note']}")
    return "\n".join(lines) + "\n"


def _badge_colors(label):
    u = label.upper()
    if u in {"PASS", "ADOPT", "WINNER"}:
        return "#064E3B", "#34D399"
    if u in {"REVIEW", "FALLBACK", "SKIPPED"}:
        return "#451A03", "#FBBF24"
    return "#4C0519", "#FB7185"


def _trunc(text, max_len):
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def render_svg(payload):
    width = 820
    candidates = payload["candidates"][:4]
    scores = list(payload["scores"].items())[:8]
    rounds = payload["rounds"][:3]
    summary = payload["summary"]

    y = 148
    cand_block_h = 34 + max(len(candidates), 1) * 30 + 14
    score_rows = (len(scores) + 1) // 2 if scores else 0
    score_block_h = (36 + score_rows * 34 + 14) if score_rows else 0
    round_block_h = (34 + len(rounds) * 26 + 14) if rounds else 0
    height = y + cand_block_h + score_block_h + round_block_h + 52

    v_bg, v_fg = _badge_colors(summary["verdict"])
    a_bg, a_fg = _badge_colors(payload["audit_verdict"])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Audition Scorecard">',
        "  <defs>",
        '    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#0B1120"/>',
        '      <stop offset="100%" stop-color="#111827"/>',
        "    </linearGradient>",
        '    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">',
        '      <stop offset="0%" stop-color="#38BDF8"/>',
        '      <stop offset="100%" stop-color="#34D399"/>',
        "    </linearGradient>",
        "  </defs>",
        f'  <rect width="{width}" height="{height}" rx="18" fill="url(#bg)" stroke="#1F2937" stroke-width="1.5"/>',
        f'  <rect x="0" y="0" width="{width}" height="4" rx="2" fill="url(#accent)"/>',
        # Header
        '  <text x="32" y="42" fill="#38BDF8" font-family="ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif" font-size="12" font-weight="700" letter-spacing="1.6">AUDITION SCORECARD</text>',
        f'  <text x="32" y="72" fill="#F9FAFB" font-family="ui-sans-serif,system-ui,-apple-system,Segoe UI,sans-serif" font-size="22" font-weight="700">{escape(_trunc(payload["task"], 56))}</text>',
        f'  <text x="32" y="96" fill="#9CA3AF" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12">Capability: {escape(_trunc(payload["capability"], 64))}</text>',
        # Verdict pill
        f'  <rect x="{width - 172}" y="28" width="140" height="36" rx="18" fill="{v_bg}" stroke="{v_fg}" stroke-width="1.2"/>',
        f'  <text x="{width - 102}" y="51" text-anchor="middle" fill="{v_fg}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="14" font-weight="700">{escape(summary["verdict"])} · {summary["avg"]}/5</text>',
        # Winner + Audit strip
        f'  <rect x="32" y="110" width="{width - 64}" height="28" rx="8" fill="#162032" stroke="#1E293B"/>',
        f'  <text x="44" y="128" fill="#E5E7EB" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12">Winner: <tspan fill="#34D399" font-weight="700">{escape(_trunc(payload["winner"], 42))}</tspan></text>',
        f'  <rect x="{width - 236}" y="114" width="194" height="20" rx="6" fill="{a_bg}"/>',
        f'  <text x="{width - 139}" y="128" text-anchor="middle" fill="{a_fg}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" font-weight="700">AUDIT: {escape(payload["audit_verdict"])} ({payload["files_scanned"]} files)</text>',
    ]

    # Candidates section
    cy = y + 20
    parts.append(
        f'  <text x="32" y="{cy}" fill="#94A3B8" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">CANDIDATE AUDITION</text>'
    )
    cy += 14
    for c in candidates:
        bg, fg = _badge_colors(c["status"])
        parts.append(
            f'  <rect x="32" y="{cy}" width="{width - 64}" height="24" rx="6" fill="#0F172A"/>'
        )
        parts.append(
            f'  <text x="44" y="{cy + 16}" fill="#E2E8F0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12">{escape(_trunc(c["id"], 36))}</text>'
        )
        parts.append(
            f'  <text x="372" y="{cy + 16}" text-anchor="end" fill="#94A3B8" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11">{escape(c["installs"])}</text>'
        )
        parts.append(
            f'  <rect x="386" y="{cy + 3}" width="84" height="18" rx="9" fill="{bg}"/>'
        )
        parts.append(
            f'  <text x="428" y="{cy + 16}" text-anchor="middle" fill="{fg}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="10" font-weight="700">{escape(c["status"])}</text>'
        )
        parts.append(
            f'  <text x="482" y="{cy + 16}" fill="#9CA3AF" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11.5">{escape(_trunc(c["note"], 42))}</text>'
        )
        cy += 30
    y += cand_block_h

    # Dimension scores bars (2 columns)
    if scores:
        sy = y + 18
        parts.append(
            f'  <text x="32" y="{sy}" fill="#94A3B8" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">QUALITY GATE RUBRIC (PASS = AVG ≥ 4.0, MIN ≥ 3.0)</text>'
        )
        sy += 16
        col_w = 364
        bar_w = 180
        for idx, (dim, val) in enumerate(scores):
            col = idx % 2
            row = idx // 2
            x0 = 32 + col * (col_w + 28)
            y0 = sy + row * 34
            fill_w = max(0, min(bar_w, int((val / 5.0) * bar_w)))
            bar_color = "#34D399" if val >= 4.0 else ("#FBBF24" if val >= 3.0 else "#FB7185")
            parts.append(
                f'  <text x="{x0}" y="{y0 + 14}" fill="#E2E8F0" font-family="ui-sans-serif,system-ui,sans-serif" font-size="12.5">{escape(dim.replace("_", " ").title())}</text>'
            )
            parts.append(
                f'  <rect x="{x0 + 132}" y="{y0 + 4}" width="{bar_w}" height="12" rx="6" fill="#1E293B"/>'
            )
            parts.append(
                f'  <rect x="{x0 + 132}" y="{y0 + 4}" width="{fill_w}" height="12" rx="6" fill="{bar_color}"/>'
            )
            parts.append(
                f'  <text x="{x0 + 324}" y="{y0 + 14}" fill="#F8FAFC" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700">{val:g}/5</text>'
            )
        y += score_block_h

    # Iteration history
    if rounds:
        ry = y + 18
        parts.append(
            f'  <text x="32" y="{ry}" fill="#94A3B8" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">ITERATION LOOP</text>'
        )
        ry += 16
        for r in rounds:
            bg, fg = _badge_colors(r["verdict"])
            parts.append(
                f'  <rect x="32" y="{ry - 12}" width="54" height="18" rx="5" fill="{bg}"/>'
            )
            parts.append(
                f'  <text x="59" y="{ry + 1}" text-anchor="middle" fill="{fg}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10.5" font-weight="700">{escape(r["label"])}</text>'
            )
            parts.append(
                f'  <text x="96" y="{ry + 1}" fill="#E2E8F0" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5" font-weight="700">{escape(r["avg"])}/5 · {escape(r["verdict"])}</text>'
            )
            parts.append(
                f'  <text x="228" y="{ry + 1}" fill="#9CA3AF" font-family="ui-sans-serif,system-ui,sans-serif" font-size="12">{escape(_trunc(r["note"], 72))}</text>'
            )
            ry += 26
        y += round_block_h

    # Footer
    parts.append(
        f'  <line x1="32" y1="{height - 38}" x2="{width - 32}" y2="{height - 38}" stroke="#1E293B" stroke-width="1"/>'
    )
    parts.append(
        f'  <text x="32" y="{height - 16}" fill="#64748B" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11">npx skills add MohamedO6/audition</text>'
    )
    parts.append(
        f'  <text x="{width - 32}" y="{height - 16}" text-anchor="end" fill="#64748B" font-family="ui-sans-serif,system-ui,sans-serif" font-size="11">Don\'t collect skills. Acquire capabilities.</text>'
    )
    parts.append("</svg>\n")
    return "\n".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--task", required=True, help="user-facing task title")
    ap.add_argument("--capability", required=True, help="precise capability name")
    ap.add_argument("--winner", required=True, help="winning skill id")
    ap.add_argument("--audit-verdict", default="ADOPT", choices=["ADOPT", "REVIEW", "REJECT"])
    ap.add_argument("--files-scanned", type=int, default=1)
    ap.add_argument(
        "--candidate",
        action="append",
        default=[],
        help="candidate entry: 'id|installs|STATUS|note' (repeatable)",
    )
    ap.add_argument(
        "--scores",
        default="",
        help="comma-separated dimension=score pairs (e.g. 'hook=4,sound=5')",
    )
    ap.add_argument(
        "--round",
        action="append",
        default=[],
        help="iteration round: 'v1:2.8:FAIL:reason' (repeatable)",
    )
    ap.add_argument("--svg", default=None, help="write SVG scorecard to this path")
    ap.add_argument("--json", action="store_true", help="print JSON payload")
    args = ap.parse_args(argv)

    scores = parse_scores(args.scores)
    payload = {
        "task": args.task,
        "capability": args.capability,
        "winner": args.winner,
        "audit_verdict": args.audit_verdict,
        "files_scanned": args.files_scanned,
        "candidates": [parse_candidate(c) for c in args.candidate],
        "scores": scores,
        "summary": compute_summary(scores),
        "rounds": [parse_round(r) for r in args.round],
    }

    if args.svg:
        parent = os.path.dirname(os.path.abspath(args.svg))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.svg, "w", encoding="utf-8") as f:
            f.write(render_svg(payload))

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(render_markdown(payload), end="")
        if args.svg:
            print(f"\nSaved SVG scorecard: {args.svg}")
    return 0


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
