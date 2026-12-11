# CLAUDE.md for the dsp-tools package

This folder is the package `dsp-tools` of the uv workspace.
The overview and the commands are in the `CLAUDE.md` at the repository root.
The conventions are in `CONVENTIONS.md` (work phase) and `REVIEW.md` (review phase) of this folder.

- Paths in the files under `packages/dsp-tools/` (for example the per-module `CLAUDE.md` files and the docs)
  are relative to `packages/dsp-tools/`. `src/dsp_tools/...` means `packages/dsp-tools/src/dsp_tools/...`.
- The tests run with `packages/dsp-tools/` as the working directory.
  From the repository root, use `just dsp-tools-pytest packages/dsp-tools/test/<path>`.
