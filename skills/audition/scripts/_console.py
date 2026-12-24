"""Make script output survive any language on any console."""
import sys


def use_utf8():
    """Windows pipes default to a legacy code page that cannot print Arabic,
    CJK, or even some punctuation, and Python then crashes mid-report."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
