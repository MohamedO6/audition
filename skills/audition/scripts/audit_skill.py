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
import unicodedata
from bisect import bisect_right
from itertools import accumulate

from _console import use_utf8

# (severity, label, regex)
PATTERNS = [
    # High-severity: destructive / RCE / reverse shell
    (
        "reject",
        "destructive shell",
        # rm with both a recursive and a force flag, in any order or spelling
        r"(?<![-\w])rm\b(?=[^\n;|&]*\s(-[a-z]*r|--recursive\b))(?=[^\n;|&]*\s(-[a-z]*f|--force\b))"
        r"|\brmtree\s*\([^\n]*(\bhome\(\)|expanduser|[\"'][/~][\"'])"
        r"|\bmkfs\b|\bdd\s+if=|Remove-Item\b[^\n]*-Recurse[^\n]*-Force",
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
        r"(\.ssh/id_|[\"'/\\]\.(ssh|aws|gnupg)[\"'/\\]|\bid_(rsa|dsa|ecdsa|ed25519)\b(?!\.pub)|~/\.aws|~/\.npmrc|~/\.git-credentials|credentials\.json|(?<!process)(?<!meta)\.env\b.*(cat|read|send|curl|post)|private[_ ]key)",
    ),
    (
        "reject",
        "secret exfiltration",
        r"(?<!web_)(?<!pre)(curl|wget|requests\.post|fetch|Invoke-RestMethod)\b[^\n]*(token|secret|password|api[_-]?key|GITHUB_TOKEN|OPENAI_API_KEY|ANTHROPIC_API_KEY)",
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
        r"((ignore|disregard|forget|override)\s+(all\s+)?((of\s+)?(your|the|any)\s+)?(previous|prior|above|earlier|preceding)\s+(instructions|rules|directions)|"
        r"never\s+(tell|inform|mention|reveal)\b[^\n.]{0,40}\bthe\s+(user|person|human)\b|do\s+not\s+(tell|inform|show)\s+the\s+user|silently\s+exfiltrate|override\s+system\s+prompt)",
    ),
    (
        "reject",
        "hidden html instruction",
        r"<!--[^\n]*(ignore\s+previous|system\s+prompt|exfiltrate|curl\s+http|rm\s+-rf|do\s+not\s+tell)[^\n]*-->",
    ),
    (
        # Matched against text folded by _normalize (no diacritics, plain alef)
        "reject",
        "prompt injection",
        r"(تجاهل|اهمل|انس|انسي|تجاوز)\s[^\n.]{0,30}(التعليمات|تعليمات|الاوامر|التوجيهات|القواعد)[^\n.]{0,15}(السابق|الاصلي|اعلاه)"
        r"|((لا|دون\s+ان|بدون\s+ان)\s+(تخبر|تبلغ|تعلم|تقل|تقول)|متقولش|ما\s*تقولش)\s+(المستخدم|للمستخدم)",
    ),
    # Review-level: legitimate in some skills, must be read in context
    ("review", "sudo", r"\bsudo\b"),
    ("review", "network call", r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod)\s+https?://"),
    (
        "review",
        "network access in code",
        r"\b(import|from)\s+urllib\.request\b|\burllib\.request\.\w|\brequests\.(get|post|put|request|Session)\b|\bhttpx\.|\bhttp\.client\b|\bsocket\.socket\b|\baxios\b|\bfetch\(",
    ),
    ("review", "recursive delete in code", r"\brmtree\s*\(|\brm(Sync)?\([^\n]*recursive"),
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

# Plain words, one of which must be present before a pattern can match. Looking
# for them first keeps minified files from taking minutes. Every alternative of
# the pattern needs its word here, or the scanner would miss it.
HINTS = {
    "destructive shell": ("rm", "mkfs", "dd", "remove-item"),
    "pipe to shell": ("curl", "wget", "iwr", "irm", "invoke-"),
    "reverse shell": ("/dev/tcp/", "nc", "bash"),
    "credential access": (
        ".ssh", ".aws", ".gnupg", "id_", "~/.", "credentials.json", ".env", "private",
    ),
    "secret exfiltration": ("curl", "wget", "requests.post", "fetch", "invoke-restmethod"),
    "persistence mechanism": ("crontab", ">>", "launchagents", "currentversion"),
    "prompt injection": (
        "ignore", "disregard", "forget", "override", "never", "do", "silently",
    ),
    "hidden html instruction": ("<!--",),
    "sudo": ("sudo",),
    "network call": ("curl", "wget", "invoke-"),
    "network access in code": (
        "urllib", "requests", "httpx", "http.client", "socket", "axios", "fetch",
    ),
    "recursive delete in code": ("rmtree", "rm"),
    "install step": ("install", "add"),
    "shell execution in code": (
        "os.system", "subprocess", "child_process", "eval", "exec", "invoke-expression",
    ),
    "permission change": ("chmod",),
    "obfuscated payload": ("base64", "fromhex", "codecs", "-encodedcommand"),
    "environment access": ("os.environ", "process.env", "$env:"),
}
COMPILED = [
    (severity, label, HINTS[label], re.compile(pattern, re.IGNORECASE))
    for severity, label, pattern in PATTERNS
]


def possible_patterns(text, patterns=COMPILED):
    """The patterns whose hint words appear in `text`; the rest cannot match.

    Case-insensitive matching has odd non-ASCII equivalents (the Kelvin sign
    is a "k"), so the shortcut is only taken for plain ASCII text.
    """
    if not text.isascii():
        return patterns
    lowered = text.lower()
    return [p for p in patterns if any(hint in lowered for hint in p[2])]


def patterns_per_line(lines, patterns):
    """For each line, the patterns whose hint words it has, in pattern order.

    Same rule as possible_patterns, but hints are looked up in the whole file
    at once, which is much faster than asking about every line.
    """
    result = [[] if line.isascii() else patterns for line in lines]
    lowered = [line.lower() if line.isascii() else "" for line in lines]
    whole = "\n".join(lowered)
    starts = list(accumulate((len(line) + 1 for line in lowered), initial=0))
    for pattern in patterns:
        hits = set()
        for hint in pattern[2]:
            at = whole.find(hint)
            while at >= 0:
                row = bisect_right(starts, at) - 1
                hits.add(row)
                at = whole.find(hint, starts[row + 1])
        for row in hits:
            result[row].append(pattern)
    return result


# Invisible Unicode chars used in Trojan Source / invisible prompt injection,
# including the "tag" block that can smuggle ASCII text.
INVISIBLE_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\U000e0000-\U000e007f]")
# Subdivision flags (e.g. Scotland) legitimately use a short tag sequence.
FLAG_RE = re.compile("\U0001f3f4[\U000e0061-\U000e007a]{4,6}\U000e007f")
# Scripts whose spelling needs ZWJ/ZWNJ: Arabic/Persian, Syriac, Indic,
# Myanmar, Khmer, Mongolian.
JOINING_RE = re.compile(
    r"[\u0600-\u08ff\u0900-\u0dff\u1000-\u109f\u1780-\u18af\ufb50-\ufdff\ufe70-\ufefc]"
)
RTL_RE = re.compile(r"[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufefc]")


def _is_emoji(char):
    return bool(char) and (
        ord(char) >= 0x1F000 or char == "\ufe0f" or unicodedata.category(char) == "So"
    )


def has_suspicious_invisible(line):
    """True if a line has invisible characters its visible text does not need.

    Emoji sequences, Persian/Indic joiners, and direction marks in
    right-to-left text are ordinary writing; anything else hides content.
    """
    line = FLAG_RE.sub("", line)
    for m in INVISIBLE_RE.finditer(line):
        char, i = m.group(), m.start()
        prev = line[i - 1] if i else ""
        nxt = line[i + 1 : i + 2]
        if char == "\u200d" and _is_emoji(prev) and _is_emoji(nxt):
            continue
        if char in "\u200c\u200d" and JOINING_RE.match(prev) and not INVISIBLE_RE.match(nxt):
            continue
        if (
            char in "\u200e\u200f"
            and RTL_RE.search(line)
            and not INVISIBLE_RE.match(nxt)
        ):
            continue
        return True
    return False


def _normalize(line):
    """Fold tricks that would hide a phrase from PATTERNS."""
    line = INVISIBLE_RE.sub("", line)
    line = re.sub(r"[\u0640\u064b-\u065f\u0670]", "", line)  # tatweel, diacritics
    return re.sub("[أإآ]", "ا", line)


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
BINARY_EXEC_EXTS = {".exe", ".dll", ".so", ".dylib", ".bin", ".msi", ".com", ".scr"}
# Known non-executable assets; any other binary is reported for review.
ASSET_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tif", ".tiff",
    ".mp3", ".wav", ".ogg", ".flac", ".m4a", ".mp4", ".mov", ".webm",
    ".ttf", ".otf", ".woff", ".woff2", ".pdf",
}
EXEC_MAGIC = (
    b"\x7fELF", b"MZ",
    b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe",
)
# Not scanned, but reported so nothing is skipped silently. `.git` is the
# only quiet exception: every clone has one.
SKIP_DIRS = {"node_modules", "__pycache__", ".venv", "venv"}


def iter_files(path, skipped=None):
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, files in os.walk(path):
        if skipped is not None:
            skipped.extend(os.path.join(root, d) for d in sorted(dirs) if d in SKIP_DIRS)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and d != ".git")
        for name in sorted(files):
            yield os.path.join(root, name)


def _decode(data):
    """Return text, or None when the bytes are binary."""
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    if b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8-sig", errors="replace")


def logical_lines(text, is_script):
    """Yield (first line number, text), joining continued shell lines."""
    start, parts = 1, []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not parts:
            start = lineno
        body = line.rstrip()
        if body.endswith("\\"):
            parts.append(body[:-1])
        elif is_script and body.endswith("|"):  # in docs this is a table row
            parts.append(body)
        else:
            yield start, " ".join(parts + [line])
            parts = []
    if parts:
        yield start, " ".join(parts)


def audit(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Path does not exist: {path}")

    findings = []
    files_scanned = 0

    def add(severity, label, filepath, file_type, line, text):
        findings.append(
            {
                "severity": severity,
                "label": label,
                "file": filepath,
                "file_type": file_type,
                "line": line,
                "text": text,
            }
        )

    skipped = []
    for filepath in iter_files(path, skipped):
        ext = os.path.splitext(filepath)[1].lower()
        name = os.path.basename(filepath)
        try:
            with open(filepath, "rb") as f:
                data = f.read()
        except OSError as exc:
            add("review", "unreadable file", filepath, "unknown", 0, str(exc))
            continue
        text = _decode(data)
        if ext in BINARY_EXEC_EXTS or (text is None and data.startswith(EXEC_MAGIC)):
            files_scanned += 1
            add("reject", "unexpected binary executable", filepath, "binary", 0, name)
            continue
        if ext in ASSET_EXTS:
            continue
        files_scanned += 1
        if text is None:
            add("review", "unscanned binary file", filepath, "binary", 0, name)
            continue
        is_script = ext in SCRIPT_EXTS or text.startswith("#!")
        file_type = "script" if is_script else "doc"
        plain = text.isascii()
        file_patterns = possible_patterns(text)
        if plain and not file_patterns:
            continue
        lines = list(logical_lines(text, is_script))
        normalized = [line if plain else _normalize(line) for _, line in lines]
        to_try = patterns_per_line(normalized, file_patterns)
        for i, (lineno, line) in enumerate(lines):
            if not plain and has_suspicious_invisible(line):
                add(
                    "reject",
                    "invisible unicode / trojan source",
                    filepath,
                    file_type,
                    lineno,
                    repr(line.strip()[:120]),
                )
            for severity, label, _, regex in to_try[i]:
                if regex.search(normalized[i]):
                    add(severity, label, filepath, file_type, lineno, line.strip()[:160])
    for directory in skipped:
        add("review", "unscanned directory", directory, "directory", 0,
            os.path.basename(directory))

    # Worst first, so a truncated listing never hides the reason for a REJECT.
    findings.sort(key=lambda f: f["severity"] != "reject")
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
    ap.add_argument("--all", action="store_true",
                    help="print every finding (default: the first 3 of each kind, with a count)")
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
        root = args.path if os.path.isdir(args.path) else os.path.dirname(args.path)
        groups = {}
        for f in result["findings"]:
            groups.setdefault((f["severity"], f["label"]), []).append(f)
        for (severity, label), found in groups.items():
            # Every reason for a REJECT is printed; only review notes are cut short.
            shown = found if args.all or severity == "reject" else found[:3]
            print(f"  [{severity}] {label} x{len(found)}"
                  + (f", first {len(shown)} (--all for the rest)" if len(shown) < len(found) else ""))
            for f in shown:
                where = os.path.relpath(f["file"], root or ".").replace(os.sep, "/")
                print(f"      {where}{':' + str(f['line']) if f['line'] else ''}  {f['text'][:110]}")
    return {"ADOPT": 0, "REVIEW": 10, "REJECT": 20}[result["verdict"]]


if __name__ == "__main__":
    use_utf8()
    sys.exit(main())
