# CLAUDE.md for dsp-vre

`dsp-vre` is the Python client library for the DSP-API of a DSP server.
The decisions about its interface are in `docs/developers/adr/` of this package, the interface of `create` in
`docs/create-interface.md`.

## Conventions

- `CONVENTIONS.md`: the rules for the work phase.
- `REVIEW.md`: the checklist for the review phase.
- `CONTEXT.md`: the vocabulary of the public interface.
- `docs/error-model.md`: the result model that new and changed operations use.
- The skill `vre-docs` (`.claude/skills/vre-docs/SKILL.md` at the repository root): when the docs need a change,
  and when the change is complete.

## Commands

Run the commands from the repository root:

- Unit tests: `just vre-unittests`
- Type checking: `just mypy-vre`
- Docs: `just vre-docs-build` (strict, as in CI) and `just vre-docs-serve`. The config is `mkdocs.yml` of this package.
- Dead code: `just vulture-vre`. A name that only dsp-tools or a Protocol uses goes into `.vulture_whitelist.py`.
- Paths in this package are relative to `packages/dsp-vre/`. The tests run with this folder as the working directory.
- E2E test of the set-up of a project with the operations: `packages/dsp-tools/test/e2e/commands/project/test_vre_set_up_project.py`,
  because the testcontainers set-up is in dsp-tools. Open decision: the e2e set-up of `dsp-vre`
  (its own testcontainers set-up, or a shared one).
