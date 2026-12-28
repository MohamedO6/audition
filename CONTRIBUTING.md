# Contributing to Audition

Thank you for helping make **Audition** sharper, safer, and more useful for
everyone!

## Design Principles

1. **Zero external Python dependencies** — every script in
   `skills/audition/scripts/` must run on Python 3.10+ using the standard
   library alone (optional system tools like `npx`, `ffmpeg`, or `Pillow` must
   degrade gracefully with clear messages).
2. **Self-contained skill directory** — everything an agent needs at runtime
   lives inside `skills/audition/` so `npx skills add MohamedO6/audition` works
   out of the box on every host.
3. **Cross-platform by default** — code must work cleanly on Linux, macOS, and
   Windows (no POSIX-only shell assumptions, safe path handling, ANSI stripping).
4. **Honest quality over hype** — rubrics, security checks, and demos must
   report real numbers and real shortfalls.

## Running Tests Locally

```bash
python -m unittest discover -s tests -v
```

## Great Places to Contribute

- **Security patterns** in `skills/audition/scripts/audit_skill.py` (with unit
  tests for both true positives and false-positive edge cases).
- **New rubric types** in `skills/audition/references/quality-bar.md` and
  corresponding inspection checks in `skills/audition/scripts/quality_gate.py`.
- **Ranking and registries** in `skills/audition/scripts/scout.py`. Run
  `benchmarks/discovery.py` before and after, and report both.
- **End-to-end examples** in `examples/` showing real before/after auditions
  with verified outputs.

## Pull Request Checklist

- [ ] All unit tests pass (`python -m unittest discover -s tests -v`).
- [ ] New behavior is covered by tests in `tests/test_audition.py`.
- [ ] No external Python dependencies added to `skills/audition/scripts/`.
- [ ] `SKILL.md` and `README.md` updated if CLI flags or steps changed.
