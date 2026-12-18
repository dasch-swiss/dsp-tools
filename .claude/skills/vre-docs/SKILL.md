---
name: vre-docs
description: >-
  This skill should be used whenever a change to dsp-vre (`packages/dsp-vre/`) adds or changes a public name,
  an operation, a behaviour that a user can see, or a docs page under `packages/dsp-vre/docs/`. It decides IF the
  docs need a change and gives the steps to write it: docstring, `:::` directive, heading, nav and checks.
  Trigger it for "add a factory", "add an operation", "add a dataclass or enum to dsp-vre", "document this in
  dsp-vre", "write a page for dsp-vre", or "do the dsp-vre docs need an update?". For the docs of dsp-tools and
  xmllib, use `update-docs`.
allowed-tools: Read, Edit, Write, Glob, Grep, Bash
---

# Write the docs of dsp-vre

The rules are in `packages/dsp-vre/CONVENTIONS.md`, sections "Docs", "Writing Style" and "Docstrings".
This skill gives the order of the steps. It does not repeat the rules.
Paths are relative to `packages/dsp-vre/`.

## Step 1: Is a docs change necessary?

A change of the docs is necessary if the change adds, removes or changes one of these:

- A public name: a factory, an operation, a dataclass, an enum or a `type` alias of a `vre_*` module.
- A parameter, a field, an enum member or a return value of a public name.
- A behaviour that the user can see: a precondition, what counts as an existing item, a problem kind.

A change of the docs is not necessary for a refactor, an internal module or a bug fix that restores the
documented behaviour. If the docs described the wrong behaviour, correct them.

If no change is necessary, stop.

## Step 2: Write the docstring

The docstring is the reference. mkdocstrings renders it on the user page.

1. Write a summary line. Write the details of the name in the docstring, not on a page.
2. Add the `Args:`, `Returns:` and `Attributes:` sections. Write no types: the docs take them from the signature.
3. Use only the terms of `CONTEXT.md`. Write in the style of "Writing Style" in `CONVENTIONS.md`.
4. Write no `Examples:` section.
5. For an operation: state the precondition and what counts as an existing item.
6. For a `type` alias: write a docstring below it, so that the types in the docs link to it.

## Step 3: Put the name on a page

1. Find the user page of the domain in `docs/user/`. A name that all domains use goes into
   `docs/user/working-with-dsp-vre/`.
2. Put the `:::` directive of the module under the correct h2 heading:
   `## Factory Functions`, `## Server Operations` or `## Dataclasses`.
   A module that is already on the page needs no change.
3. A new page: add it to the `nav` of `mkdocs.yml`. The strict build fails on a page that is not in the nav.
4. Prose on a page: write only what applies to more than one name, for example the rules of all operations on the
   Results page. Link to the name, do not explain it again.
   Link each mention of a public name, also in a docstring. See "Docs" in `CONVENTIONS.md`.
5. A code block: write a script in `docs/examples/` and include it with `{% include %}`.
6. A risk of incomplete or wrong data: write `!!! attention`. Extra information: write `!!! note`.
7. A new workflow page in `docs/user/workflows/`: add a mermaid diagram and a minimal example script.
8. A change of the structure or of an engine package: update the developer page in `docs/developers/`.

## Step 4: Check

Run from the repository root:

1. `just vre-docs-links`: links each mention of a public name. Read the diff: the script wraps long lines.
2. `just vre-pydoclint`: each argument, attribute and return value has an entry.
3. `just vre-docs-build`: the strict build passes. A link that does not resolve fails it.
4. Each type in the new tables links: `site/` has no `<span title="dsp_vre....">` for a class or a type alias.
   Exceptions: a type parameter such as `P`, and the clients of `dsp_vre.clients`.
5. `just markdownlint`, `just ruff-check` and `just mypy-vre`.
6. Read the rendered page with `just vre-docs-serve`.

## Keep this skill current

If a new rule for the docs goes into `CONVENTIONS.md`, add its step here. Do not copy the rule.
