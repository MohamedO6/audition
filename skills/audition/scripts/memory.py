#!/usr/bin/env python3
"""Persistent capability memory & failure cache for audition (Step 7).

Stores:
  - `entries`: capability -> winning skill -> rationale -> usage count -> date
    so the next similar task starts at Step 6 instead of re-auditioning.
  - `disqualified`: skills that failed security or environment checks (e.g.
    missing API key or headless Chrome) so future auditions skip them fast.

Usage:
    python3 memory.py record "parametric CAD STEP/STL" --skill earthtojake/text-to-cad@cad --why "Passed bounds & STEP checks" --score 4.5
    python3 memory.py disqualify heygen-com/hyperframes@hyperframes-cli --reason "headless Chrome unavailable in sandbox"
    python3 memory.py lookup "CAD 3D print"
    python3 memory.py list
    python3 memory.py remove "parametric CAD STEP/STL"
"""
import argparse
from datetime import date
import json
import os
import re
import sys

from _console import use_utf8

DEFAULT_STORE = os.path.join(".audition", "memory.json")
# Shared by all of the user's projects. Written only when --global is given.
GLOBAL_STORE = os.path.join(os.path.expanduser("~"), ".audition", "memory.json")
TOKEN_RE = re.compile(r"[^\W_]+")  # any script, not just Latin
# Words that say nothing about which capability is meant.
STOPWORDS = frozenset(
    """a an and are as at be best by can create do for from generate get give help
    how i in into is it job make me my need of on or our please skill skills
    some task that the this to tool use using want we with you your
    اريد اعمل اعملي انا الى على عايز عاوز عن في لي من هذا هذه و""".split()
)
MATCH_FLOOR = 0.5  # share of the query's words an entry must cover to be listed
STRONG_MATCH = 0.75  # share needed before a match may replace a fresh search
STALE_DAYS = 90


def _tokenize(text):
    """Meaningful words of `text`, with a plain plural `s` folded away."""
    words = (w for w in TOKEN_RE.findall(text.lower()) if w not in STOPWORDS)
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words}


def match_ratio(query, text):
    """Share of the query's meaningful words that appear in `text` (0.0-1.0)."""
    q_tokens = _tokenize(query)
    return len(q_tokens & _tokenize(text)) / len(q_tokens) if q_tokens else 0.0


def _is_stale(iso_date, today=None, max_days=STALE_DAYS):
    if not iso_date:
        return False
    try:
        recorded = date.fromisoformat(iso_date)
    except ValueError:
        return False
    ref = today or date.today()
    return (ref - recorded).days > max_days


def load_memory(store_path=DEFAULT_STORE):
    if not os.path.isfile(store_path):
        return {"version": 2, "entries": [], "disqualified": []}
    try:
        with open(store_path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            data.setdefault("version", 2)
            data.setdefault("disqualified", [])
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"version": 2, "entries": [], "disqualified": []}


def recall(store_path=DEFAULT_STORE, global_path=None):
    """Project memory plus the shared one. The project wins when they disagree."""
    project, shared = load_memory(store_path), load_memory(global_path or GLOBAL_STORE)
    merged = {"version": 2}
    for kind, key in (("entries", "capability"), ("disqualified", "skill")):
        known = {item.get(key, "").strip().lower() for item in project[kind]}
        merged[kind] = project[kind] + [
            item for item in shared[kind] if item.get(key, "").strip().lower() not in known]
    # A skill that won here is usable here, whatever another project found.
    winners = {e.get("skill", "").strip().lower() for e in project["entries"]}
    here = {d.get("skill", "").strip().lower() for d in project["disqualified"]}
    merged["disqualified"] = [
        d for d in merged["disqualified"]
        if d.get("skill", "").strip().lower() in here
        or d.get("skill", "").strip().lower() not in winners]
    return merged


def save_memory(data, store_path=DEFAULT_STORE):
    parent = os.path.dirname(os.path.abspath(store_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(store_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def record_choice(
    capability,
    skill,
    why,
    verdict="ADOPT",
    score=None,
    store_path=DEFAULT_STORE,
):
    data = load_memory(store_path)
    key = capability.strip().lower()
    uses = 1
    replaced_idx = None
    for i, existing in enumerate(data["entries"]):
        if existing.get("capability", "").strip().lower() == key:
            replaced_idx = i
            if existing.get("skill") == skill.strip():
                uses = int(existing.get("uses", 1)) + 1
            break

    entry = {
        "capability": capability.strip(),
        "skill": skill.strip(),
        "why": why.strip(),
        "audit_verdict": verdict,
        "quality_score": score,
        "uses": uses,
        "updated_at": date.today().isoformat(),
    }
    if replaced_idx is not None:
        data["entries"][replaced_idx] = entry
    else:
        data["entries"].append(entry)
    save_memory(data, store_path)
    return entry


def disqualify_skill(skill, reason, kind="environment", store_path=DEFAULT_STORE):
    """Remember a skill that failed in this environment or failed security audit."""
    data = load_memory(store_path)
    sid = skill.strip()
    record = {
        "skill": sid,
        "reason": reason.strip(),
        "kind": kind,
        "recorded_at": date.today().isoformat(),
    }
    for i, existing in enumerate(data["disqualified"]):
        if existing.get("skill", "").strip().lower() == sid.lower():
            data["disqualified"][i] = record
            save_memory(data, store_path)
            return record
    data["disqualified"].append(record)
    save_memory(data, store_path)
    return record


def is_disqualified(skill, store_path=DEFAULT_STORE):
    data = load_memory(store_path)
    sid = skill.strip().lower()
    for d in data.get("disqualified", []):
        if d.get("skill", "").strip().lower() == sid:
            return d
    return None


def lookup_capability(query, store_path=DEFAULT_STORE, limit=5, data=None):
    data = data or load_memory(store_path)
    scored = []
    for entry in data["entries"]:
        # `why` is free-form rationale, so it is no evidence of a match.
        ratio = match_ratio(
            query, f"{entry.get('capability', '')} {entry.get('skill', '')}"
        )
        if ratio >= MATCH_FLOOR:
            enriched = dict(entry)
            enriched["match"] = round(ratio, 2)
            enriched["stale"] = _is_stale(entry.get("updated_at"))
            scored.append((ratio, enriched))
    scored.sort(key=lambda x: (-x[0], x[1].get("updated_at", "")))
    return [item[1] for item in scored[:limit]]


def remove_capability(capability, store_path=DEFAULT_STORE):
    data = load_memory(store_path)
    key = capability.strip().lower()
    before = len(data["entries"])
    data["entries"] = [
        e for e in data["entries"] if e.get("capability", "").strip().lower() != key
    ]
    removed = len(data["entries"]) < before
    if removed:
        save_memory(data, store_path)
    return removed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", default=DEFAULT_STORE, help="path to memory JSON file")
    ap.add_argument("--json", action="store_true", help="output JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_rec = sub.add_parser("record", help="save a capability -> winning skill mapping")
    p_rec.add_argument("capability", help="precise capability name")
    p_rec.add_argument("--skill", required=True, help="winning skill id (owner/repo@skill)")
    p_rec.add_argument("--why", required=True, help="why it won the audition")
    p_rec.add_argument(
        "--verdict",
        default="ADOPT",
        choices=["ADOPT", "REVIEW"],
        help="security audit verdict",
    )
    p_rec.add_argument(
        "--score", type=float, default=None, help="quality-gate average score"
    )

    p_rec.add_argument("--global", dest="everywhere", action="store_true",
                       help="remember it for the user's other projects too")

    p_disq = sub.add_parser(
        "disqualify", help="remember a skill that failed audit or environment checks"
    )
    p_disq.add_argument("skill", help="skill id (owner/repo@skill)")
    p_disq.add_argument("--reason", required=True, help="why it failed")
    p_disq.add_argument(
        "--kind",
        default="environment",
        choices=["environment", "security", "quality"],
        help="failure category",
    )
    p_disq.add_argument("--global", dest="everywhere", action="store_true",
                        help="skip it in the user's other projects too")

    p_lkp = sub.add_parser("lookup", help="find a remembered skill for a capability")
    p_lkp.add_argument("query", nargs="+", help="capability keywords")
    p_lkp.add_argument("--limit", type=int, default=5)

    sub.add_parser("list", help="list all remembered capabilities and disqualifications")

    p_rm = sub.add_parser("remove", help="forget a capability mapping")
    p_rm.add_argument("capability", help="exact capability name to remove")

    args = ap.parse_args(argv)

    if getattr(args, "everywhere", False):
        if args.cmd == "record":
            record_choice(args.capability, args.skill, args.why, verdict=args.verdict,
                          score=args.score, store_path=GLOBAL_STORE)
        else:
            disqualify_skill(args.skill, args.reason, kind=args.kind, store_path=GLOBAL_STORE)

    if args.cmd == "record":
        entry = record_choice(
            args.capability,
            args.skill,
            args.why,
            verdict=args.verdict,
            score=args.score,
            store_path=args.store,
        )
        if args.json:
            print(json.dumps(entry, indent=2))
        else:
            print(
                f"Remembered: {entry['capability']} -> {entry['skill']} "
                f"(uses={entry['uses']}, {entry['updated_at']})"
            )
        return 0

    if args.cmd == "disqualify":
        rec = disqualify_skill(
            args.skill, args.reason, kind=args.kind, store_path=args.store
        )
        if args.json:
            print(json.dumps(rec, indent=2))
        else:
            print(f"Disqualified ({rec['kind']}): {rec['skill']} — {rec['reason']}")
        return 0

    if args.cmd == "lookup":
        matches = lookup_capability(
            " ".join(args.query), store_path=args.store, limit=args.limit
        )
        if args.json:
            print(json.dumps(matches, indent=2))
        else:
            if not matches:
                print("No remembered skill matches that capability.")
            for m in matches:
                stale_note = " [STALE >90d — consider re-audition]" if m.get("stale") else ""
                print(
                    f"- {m['capability']} -> {m['skill']}  "
                    f"(uses={m.get('uses', 1)}, {m['updated_at']}){stale_note}"
                )
                print(f"    why: {m['why']}")
        return 0 if matches else 1

    if args.cmd == "list":
        data = load_memory(args.store)
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            entries = data["entries"]
            disq = data["disqualified"]
            if not entries and not disq:
                print("Memory is empty.")
            for e in entries:
                print(
                    f"- {e['capability']} -> {e['skill']}  "
                    f"(uses={e.get('uses', 1)}, score={e.get('quality_score')}, {e['updated_at']})"
                )
            if disq:
                print("\nDisqualified skills:")
                for d in disq:
                    print(f"  x {d['skill']} [{d['kind']}] — {d['reason']}")
        return 0

    if args.cmd == "remove":
        removed = remove_capability(args.capability, store_path=args.store)
        if args.json:
            print(
                json.dumps(
                    {"removed": removed, "capability": args.capability}, indent=2
                )
            )
        else:
            print("Removed." if removed else "Capability not found.")
        return 0 if removed else 1

    return 0


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
