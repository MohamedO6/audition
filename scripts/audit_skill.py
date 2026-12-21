#!/usr/bin/env python3
"""Basic security audit for a skill folder or SKILL.md before install.

A skill is instructions plus possibly scripts that run with full agent
permissions. This scanner flags patterns that demand a human read:
destructive shell, pipe-to-shell, credential access, network
exfiltration, obfuscated payloads, and undeclared install steps.

Verdicts:
  ADOPT   no flags
  REVIEW  flags a human/agent must read and judge in context
  REJECT  high-severity pattern (destructive/credential/exfiltration)

Usage:
    python3 audit_skill.py path/to/skill-folder
    python3 audit_skill.py path/to/SKILL.md --json
"""
import argparse
import json
import os
import re
import sys

# (severity, label, regex)
PATTERNS = [
    ("reject", "destructive shell", r"\brm\s+-[a-z]*r[a-z]*f\b|\bmkfs\b|\bdd\s+if="),
    ("reject", "pipe to shell", r"(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba)?sh\b"),
    ("reject", "credential access", r"(\.ssh/id_|~/\.aws|credentials\.json|\.env\b.*(cat|read|send)|private[_ ]key)"),
    ("reject", "secret exfiltration", r"(curl|wget|requests\.post|fetch)\b[^\n]*(token|secret|password|api[_-]?key)"),
    ("review", "sudo", r"\bsudo\b"),
    ("review", "network call", r"\b(curl|wget)\s+https?://"),
    ("review", "install step", r"\b(pip3?|npm|npx|uv tool|brew|apt(-get)?)\s+(install|add)\b"),
    ("review", "shell execution in code", r"\b(os\.system|subprocess\.|eval\(|exec\()"),
    ("review", "permission change", r"\bchmod\s+\+x\b|\bchmod\s+777\b"),
    ("review", "obfuscated payload", r"base64\s+(-d|--decode)|fromhex\(|codecs\.decode"),
    ("review", "environment access", r"os\.environ|process\.env"),
]

TEXT_EXTS = {".md", ".py", ".js", ".ts", ".sh", ".json", ".yaml", ".yml", ".txt", ".toml"}


def iter_files(path):
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "__pycache__"}]
        for name in files:
            if os.path.splitext(name)[1].lower() in TEXT_EXTS:
                yield os.path.join(root, name)


def audit(path):
    findings = []
    files_scanned = 0
    for filepath in iter_files(path):
        files_scanned += 1
        try:
            with open(filepath, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            for severity, label, pattern in PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    findings.append(
                        {
                            "severity": severity,
                            "label": label,
                            "file": filepath,
                            "line": lineno,
                            "text": line.strip()[:160],
                        }
                    )
    if any(f["severity"] == "reject" for f in findings):
        verdict = "REJECT"
    elif findings:
        verdict = "REVIEW"
    else:
        verdict = "ADOPT"
    return {"verdict": verdict, "files_scanned": files_scanned, "findings": findings}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    result = audit(args.path)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"verdict: {result['verdict']}  (files scanned: {result['files_scanned']})")
        for f in result["findings"]:
            print(f"  [{f['severity']}] {f['label']} — {f['file']}:{f['line']}")
            print(f"      {f['text']}")
    return {"ADOPT": 0, "REVIEW": 10, "REJECT": 20}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
