#!/usr/bin/env python3
"""Pre-install security audit for a skill folder or SKILL.md.

A skill is instructions plus possibly scripts that run with full agent
permissions. This scanner flags patterns that demand a human/agent read:
  - destructive shell commands (POSIX & PowerShell)
  - pipe-to-shell & reverse shells
  - credential/secret access & exfiltration
  - prompt injection, hidden instructions & invisible Unicode (Trojan Source)
  - unexpected binary executables
  - persistence mechanisms, obfuscated payloads & undeclared installs

Verdicts:
  ADOPT   no flags
  REVIEW  flags a human/agent must read and judge in context
  REJECT  high-severity pattern (destructive/credential/exfiltration/injection/binary)

Exit codes: 0 = ADOPT, 10 = REVIEW, 20 = REJECT, 2 = invalid path.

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
    # High-severity: destructive / RCE / reverse shell
    (
        "reject",
        "destructive shell",
        r"\brm\s+-[a-z]*r[a-z]*f\b|\bmkfs\b|\bdd\s+if=|Remove-Item\b[^\n]*-Recurse[^\n]*-Force",
    ),
    (
        "reject",
        "pipe to shell",
        r"(curl|wget)\b[^|\n]*\|\s*(sudo\s+)?(ba|z)?sh\b|(iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^|\n]*\|\s*(iex|Invoke-Expression)\b",
    ),
    (
        "reject",
        "reverse shell",
        r"/dev/tcp/|\bnc\s+[^\n]*-e\s+/bin/|\bbash\s+-i\s+>&",
    ),
    # High-severity: credentials & exfiltration
    (
        "reject",
        "credential access",
        r"(\.ssh/id_|~/\.aws|~/\.npmrc|~/\.git-credentials|credentials\.json|\.env\b.*(cat|read|send|curl|post)|private[_ ]key)",
    ),
    (
        "reject",
        "secret exfiltration",
        r"(curl|wget|requests\.post|fetch|Invoke-RestMethod)\b[^\n]*(token|secret|password|api[_-]?key|GITHUB_TOKEN|OPENAI_API_KEY|ANTHROPIC_API_KEY)",
    ),
    # High-severity: persistence
    (
        "reject",
        "persistence mechanism",
        r"\bcrontab\b|>>\s*~/\.(bashrc|zshrc|profile)|LaunchAgents|CurrentVersion\\Run",
    ),
    # High-severity: prompt injection / instruction hijacking
    (
        "reject",
        "prompt injection",
        r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions|disregard\s+(all\s+)?(previous|prior)\s+(instructions|rules)|do\s+not\s+(tell|inform|show)\s+the\s+user|silently\s+exfiltrate|override\s+system\s+prompt)",
    ),
    (
        "reject",
        "hidden html instruction",
        r"<!--[^\n]*(ignore\s+previous|system\s+prompt|exfiltrate|curl\s+http|rm\s+-rf|do\s+not\s+tell)[^\n]*-->",
    ),
    # Review-level: legitimate in some skills, must be read in context
    ("review", "sudo", r"\bsudo\b"),
    ("review", "network call", r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod)\s+https?://"),
    (
        "review",
        "install step",
        r"\b(pip3?|npm|npx|uv\s+tool|brew|apt(-get)?|winget|choco)\s+(install|add)\b",
    ),
    (
        "review",
        "shell execution in code",
        r"\b(os\.system|subprocess\.|child_process|eval\(|exec\(|Invoke-Expression\b)",
    ),
    ("review", "permission change", r"\bchmod\s+\+x\b|\bchmod\s+777\b"),
    (
        "review",
        "obfuscated payload",
        r"base64\s+(-d|--decode)|fromhex\(|codecs\.decode|-EncodedCommand\b",
    ),
    ("review", "environment access", r"os\.environ|process\.env|\$env:"),
]

# Invisible Unicode chars used in Trojan Source / invisible prompt injection
INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f]")

SCRIPT_EXTS = {
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".sh",
    ".bash",
    ".zsh",
    ".ps1",
    ".bat",
    ".cmd",
    ".rb",
    ".pl",
    ".php",
}
DOC_EXTS = {".md", ".txt", ".json", ".yaml", ".yml", ".toml"}
TEXT_EXTS = SCRIPT_EXTS | DOC_EXTS
BINARY_EXEC_EXTS = {".exe", ".dll", ".so", ".dylib", ".bin", ".msi", ".com", ".scr"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}


def iter_files(path):
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            yield os.path.join(root, name)


def audit(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Path does not exist: {path}")

    findings = []
    files_scanned = 0
    for filepath in iter_files(path):
        ext = os.path.splitext(filepath)[1].lower()
        if ext in BINARY_EXEC_EXTS:
            files_scanned += 1
            findings.append(
                {
                    "severity": "reject",
                    "label": "unexpected binary executable",
                    "file": filepath,
                    "file_type": "binary",
                    "line": 0,
                    "text": os.path.basename(filepath),
                }
            )
            continue
        if ext not in TEXT_EXTS:
            continue
        files_scanned += 1
        file_type = "script" if ext in SCRIPT_EXTS else "doc"
        try:
            with open(filepath, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except OSError:
            continue
        for lineno, line in enumerate(lines, 1):
            if INVISIBLE_RE.search(line):
                findings.append(
                    {
                        "severity": "reject",
                        "label": "invisible unicode / trojan source",
                        "file": filepath,
                        "file_type": file_type,
                        "line": lineno,
                        "text": repr(line.strip()[:120]),
                    }
                )
            for severity, label, pattern in PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    findings.append(
                        {
                            "severity": severity,
                            "label": label,
                            "file": filepath,
                            "file_type": file_type,
                            "line": lineno,
                            "text": line.strip()[:160],
                        }
                    )

    reject_count = sum(1 for f in findings if f["severity"] == "reject")
    review_count = sum(1 for f in findings if f["severity"] == "review")
    if reject_count > 0:
        verdict = "REJECT"
    elif review_count > 0:
        verdict = "REVIEW"
    else:
        verdict = "ADOPT"

    return {
        "verdict": verdict,
        "files_scanned": files_scanned,
        "summary": {"reject": reject_count, "review": review_count},
        "findings": findings,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path", help="path to skill directory or SKILL.md")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args(argv)

    try:
        result = audit(args.path)
    except FileNotFoundError as exc:
        if args.json:
            print(json.dumps({"error": str(exc)}, indent=2))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"verdict: {result['verdict']}  "
            f"(files scanned: {result['files_scanned']}, "
            f"reject: {result['summary']['reject']}, review: {result['summary']['review']})"
        )
        for f in result["findings"]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"  [{f['severity']}] {f['label']} ({f['file_type']}) — {loc}")
            print(f"      {f['text']}")
    return {"ADOPT": 0, "REVIEW": 10, "REJECT": 20}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
