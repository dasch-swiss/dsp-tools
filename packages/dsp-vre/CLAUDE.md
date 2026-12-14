# CLAUDE.md for dsp-vre

`dsp-vre` is the Python client library for the DSP-API of a DSP server.
The decisions about its interface are in `docs/developers/adr/` of this package, the interface of `create` in
`docs/create-interface.md`.

## Rules

- `dsp_vre` never imports `dsp_tools`. The dependency goes in one direction only.
  The ruff rule `TID251` (banned-api in `pyproject.toml`) enforces this.
- The dataclasses and enums are in a `models/` package. The factories are in the module above it,
  for example `ClassName` in `models/names.py` and `class_name` in `names.py`.
  The server operations of a domain are in its `operations.py`, for example `add_group` in `permissions/operations.py`.
  A module never mixes these kinds.
- Each class of `_create/` is in `_create/models/`, also a private one. The other modules of `_create/` hold functions.
- The fixed IRIs of the server (prefixes, built-in groups, licenses) are in `_constants.py`. Import them from there.
- The user docs (`docs/user/`) and the diagrams of the developer docs (`docs/developers/`) describe the code as it
  is. Both follow the domains. Update them in the same change as the public interface or the pipeline in `_create/`.
- A workflow page in `docs/user/workflows/` has a mermaid diagram and a minimal example script in `docs/examples/`.
  The page embeds the script with `{% include %}`. `just ruff-check` and `just mypy-vre` check the script.
  No test runs it.
- The package has no file formats: no parsing or writing of JSON project files, XML data files or Excel files.
  Input and output are Python objects.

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
