---
name: vre-docs
description: >-
  This skill should be used whenever a change to dsp-vre (`packages/dsp-vre/`) adds or changes a public name,
  an operation, a behaviour that a user can see, or a docs page under `packages/dsp-vre/docs/`. It decides IF the
  docs need a change and what a complete docs change is. Trigger it for "add a factory", "add an operation",
  "add a dataclass or enum to dsp-vre", "document this in dsp-vre", "write a page for dsp-vre", or
  "do the dsp-vre docs need an update?". For the docs of dsp-tools and xmllib, use `update-docs`.
allowed-tools: Read, Edit, Write, Glob, Grep, Bash
---

# Write the docs of dsp-vre

The rules are in `packages/dsp-vre/CONVENTIONS.md`, sections "Docs", "Writing Style" and "Docstrings".
This skill states when the docs need a change and when the change is complete. It does not repeat the rules.

## When the docs need a change

The docs need a change if the change adds, removes or changes:

- A public name in the `__all__` of a `vre_*` module.
- A parameter, a field, an enum member or a return value of a public name.
- A behaviour that the user can see, for example a precondition, an existing item or a problem kind.
- The structure of the internal modules: the plan of an operation, a primitive or a conversion.
  The developer pages in `docs/developers/` show it.

A refactor, an internal module or a bug fix that restores the documented behaviour needs no change.
If the docs describe the wrong behaviour, correct them.

## The goal

A user who reads only the rendered docs can use the name correctly:

- The docstring tells what the name does, what the user must know before the call, and what can go wrong.
  It does not repeat the name or the signature.
- The name is on the page of its domain, under the correct heading, and each mention of it links to it.
- The page is in the `nav` of `mkdocs.yml`.

## Done when

Each check passes, from the repository root:

- `just vre-docs-links-check`. If it fails, run `just vre-docs-links` and read the diff.
- `just vre-pydoclint`.
- `just vre-docs-build`, and `site/` has no unresolved type (see "Docstrings" in `CONVENTIONS.md`).
- `just markdownlint`, `just ruff-check` and `just mypy-vre`.

Then read the rendered page with `just vre-docs-serve`.

## Keep this skill current

A new rule for the docs goes into `CONVENTIONS.md`. Add a check here only if a command checks the rule.
