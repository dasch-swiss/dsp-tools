# Conventions

This file holds no rules. Each package has its own card for the work phase.
For each package that a change touches, apply the `CONVENTIONS.md` of that package:

- `packages/dsp-tools/**`: `packages/dsp-tools/CONVENTIONS.md`.
- `packages/dsp-vre/**`: `packages/dsp-vre/CONVENTIONS.md`.

A change outside the packages (`.github/`, `justfile`, `scripts/`, `docs/adr/`, `.claude/`) follows
`packages/dsp-tools/CONVENTIONS.md`.
The review checklists are in the `REVIEW.md` of each package. The root `REVIEW.md` routes to them.
