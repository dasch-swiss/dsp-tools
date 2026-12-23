# Conventions of dsp-tools

Agent reference card for the **work phase** of the package `dsp-tools`. Pair with `REVIEW.md` (review phase).
Authoritative detail lives in `docs/` (developer docs in `docs/developers/`) and
in the per-module `CLAUDE.md` files under `src/dsp_tools/`.
The `CLAUDE.md` at the repository root is only an overview that points here.
This card collects the conventions that are otherwise only enforced in review.

Paths are relative to `packages/dsp-tools/`.
A path that starts with `packages/`, `.github/` or `docs/adr/`, and the files `justfile`, `ARCH-MAP.md`,
`CONTEXT.md`, `.markdownlint.yml` and `.git-blame-ignore-revs`, are at the repository root.

## Stack

Python 3.12+, `uv` for environments and dependencies, `just` as task runner. CLI tool that talks to the
DSP-API (a remote/local Scala service). Linting: `ruff` (format + check), `mypy` (strict),
`yamllint`/`yamlfmt`, `markdownlint`, `vulture`. Tests: `pytest`
(unit / integration / e2e with testcontainers). Line length: 120.

## Code Conventions

### Functions over stateful classes

- Prefer **stateless functions** for behaviour. Use classes only to bundle data, via `@dataclass`.
- Do not write classes that carry both a lot of state and behaviour.
- Utilities (`src/dsp_tools/utils/`) are stateless with clear input/output contracts.

### Module boundaries

- **Commands never import from other commands.** Shared logic goes to `src/dsp_tools/utils/`;
  shared HTTP-route interaction goes to `packages/dsp-vre/src/dsp_vre/clients`. See
  `src/dsp_tools/utils/CLAUDE.md`.
  Two accepted exceptions:
  `ingest_xmlupload` imports from `xmlupload` (preparation, graph building, copyright holders),
  because both commands must produce the same data ([ADR 0006](../../docs/adr/0006-ingest-xmlupload-uses-bulk-data-import.md)).
  `resume_xmlupload` imports from `xmlupload` (`execute_upload`, `UploadState`, `UploadConfig`, the upload clients),
  because it continues an interrupted `xmlupload` with the state that `xmlupload` saved.
  Do not extend them to other commands.
  `ARCH-MAP.md` at the repository root lists the imports that still break this rule.
- HTTP clients (`dsp_vre/clients/`) are generic and reusable. The client classes contain **no retry loops**.
  The commands own their retry loops. They use the retry and logging helpers in
  `packages/dsp-vre/src/dsp_vre/clients/request_utils.py`.
- Never make raw HTTP requests — always go through `packages/dsp-vre/src/dsp_vre/clients/request_utils.py`
  for consistent logging, sanitisation, error handling, and retries.
- Build the HTTP call only from the `RequestParameters` object that `log_request()` received
  (`url=params.url`, `headers=params.headers`, `data=params.data_serialized`, `timeout=params.timeout`).
  Do not pass local variables or constants directly — the log must show the request that was actually sent.
  Exception: a streamed binary body (open file handle) goes in directly, because `RequestParameters` does not hold it.
- **xmllib is the public API** for programmatic XML creation (see `src/dsp_tools/xmllib/CLAUDE.md`).
  It must not import dsp-tools internals and does not know the JSON project file. The only exception:
  xmllib may import shared constants and data-format utilities from `src/dsp_tools/utils/`.
- **Literals and constants that xmllib and other parts of dsp-tools both use go in a shared constants file
  in `src/dsp_tools/utils/`** (for example `utils/geolocation_constants.py`). Do not put them in an xmllib
  module or a command module, and do not import them from there.
- **User-facing docs and docstrings do not cite xmllib internals** — describe user input in the user's
  terms (XML elements, JSON fields), not in terms of library code.
- **xmllib has one `Resource.add_<value>` method family per value type (`object` in the ontology).**
  `TextValue` is an exception: it has one family per `gui_element` (`add_simpletext`, `add_textarea`,
  `add_richtext`). A file value is a second exception: it has one family per XML element (`add_file` for
  `<bitstream>`, `add_iiif_uri` for `<iiif-uri>`).
- **Use one public, frozen dataclass per variant as the input of an xmllib value only if the value has several
  named parts whose meaning depends on a variant**, as the coordinates of a geolocation depend on its CRS
  (`GeographicCRS84`, `ProjectedLV95`, `ProjectedLV03`). The field names use the terms of the user, and
  `xmllib/__init__.py` exports each class. Do not ask the user for an enum plus a tuple instead.
- **New RDF-mapped properties must be threaded through the validate-data pipeline**
  (`get_rdf_like_data()` → property type → SHACL shape in
  `src/dsp_tools/resources/validate_data/api-shapes.ttl`). The generic resource shape is closed: a new
  property needs an explicit cardinality declaration or xmlupload fails validation.

### Types and paths

- All new code is fully type-annotated (mypy runs strict, with `warn_unreachable`). Run `just mypy`; use `dmypy restart`
  if it misbehaves.
- If mypy calls code unreachable that can run, keep the code and add `# type: ignore[unreachable]` to the line.
  This happens if a user can pass a value that the annotation excludes (a script that uses `xmllib`, an Excel cell),
  or if a type stub is too narrow. Delete code that can never run.
- Always use `pathlib.Path`, never `os.path`, and never pass paths around as strings.
- Use the `regex` package for regular expressions, never the standard-library `re`. This holds for source code and
  tests. `regex` is a dependency of `dsp-tools`.
- Use modern Python syntax and patterns.
- Put an import that only type annotations need under `if TYPE_CHECKING:`.
    - Reason: a runtime import can create a circular import. The cycle gives an `ImportError` or a partly
      initialized module.
    - Advantage: the guard removes the runtime import, and the cycle is gone. Python also does not load modules that
      only type annotations need.
    - Condition: use the guarded names only in annotations. A runtime use (for example `isinstance` or a default
      value) raises `NameError`.

### Naming

- Names are **evergreen**: never `new`/`improved`/`enhanced`. What is new today is old tomorrow.
  This holds in prose as much as in identifiers: a format or workflow called "the new format" carries
  a name that expires the day the migration ends. Name what it *is* — `text-property-based`, `attribute-based`.
- **`default_*` prefix** marks a **project-wide value that can be overridden per resource**
  (precedent: `default_permissions`, `default_data_authorship`). A field that applies directly and cannot
  be overridden does not take the prefix. These names are cross-repo API (JSON project files, XML uploads,
  dsp-api payload keys) — get them right before merging; renaming afterwards is a breaking change.
- "Default" does **not** imply auto-application. If a `default_*` value is only a suggestion in some flows
  (e.g. not applied during `xmlupload`), say so explicitly in the user docs of every feature that touches it.
- **Exception classes end in `Error`** (`MultimediaFileNotFoundError`, not `MultimediaFileNotFound`).
  Ruff `N818` enforces it. The hierarchy is in `docs/developers/architecture/error-handling.md`.
- **Catch errors around a client call with `ANY_DSP_ERROR` or `ANY_USER_ERROR`** (`dsp_tools/error/exceptions.py`),
  never with `BaseError` or `UserError` alone. The errors of `dsp_vre` do not subclass `BaseError`.

- **User-facing command hints** (docs, CLI messages, exception messages) write `uvx dsp-tools <command>`,
  because users run DSP-TOOLS with `uvx`, not from an activated environment.

### Comments

- A comment states what the reader must not break, never what the session discovered. Test: would it
  still be true and useful for someone who never saw the change that added it?
- Keep: an invariant a reader would otherwise break, a non-obvious third-party contract (lifetime,
  ownership, error/return semantics), the public API contract. One or two sentences each.
- Move out: what a change fixed or a test caught → commit body or PR; probe tables, benchmarks, corpus
  counts → `docs/` or a learning; a rejected alternative → a docs page or ADR, leaving one line and a
  link in the source.
- Delete: restatements of the code below, history ("previously", "now uses", "was changed to"), and any
  REQ id, user story, or plan-phase reference. A `TODO` without an issue id belongs in the tracker. A doc
  comment on an item a caller reaches is not a restatement: it is API surface, measured against what a
  caller needs rather than against the line below it.
- A PR description describes the code and the diff, never the commit history. "Commit 1 did X, commit 2
  fixed Y" describes the journey.
- A "why" longer than about five lines belongs in a file; the comment becomes a pointer to it. A block
  past ~12 lines is a routing signal.
- Delete by default, when adding and when trimming: per sentence, name what a reader breaks without it,
  cut the ones with no answer, unclear included, and hold each survivor to one or two sentences.
- Doc comments use Google-style docstrings, only for high-level functions or where the name cannot carry
  the intent; lower-level and test functions are self-explanatory and need none.
- CI yaml, `.toml`, `.j2` and the justfiles have no doc-comment tool, so `#` comments carry the whole
  rule there, under the same bullets as `.py`.

The rule binds every format: `.py`, CI yaml, config and `docs/` prose alike. Three notes on applying
it here:

- Three phrasings pass the test routinely and are not findings: `used to` meaning *employed to* ("a parser
  used to parse the arguments"); a marker whose baseline **is** written down nearby
  (`xmllib-docs/advanced-set-up.md` says warnings are no longer printed, directly beneath the `.env`
  snippet that causes it); and `now`/`currently`/`before` describing execution order or live server state,
  where the baseline is the program state.
- **Claims about the outside world take a date, not the present tense** — another service, a third-party
  library, another team's product. No phrasing makes these checkable from this file, so give them a date
  or a link to the authority that settles them. An undated `currently` is the worst option: it looks
  current and cannot be verified. Write such a claim in the form `As of <month year>, …`.
- Flipping the tense is not a fix: `used to fail the whole run` → `fails the whole run` is simply wrong,
  because the setting being documented is what prevents it. Either state why the code has to be this way,
  as a standing fact, or cut the sentence. Where the reason genuinely **is** a past event (a compatibility
  shim, a workaround kept for old servers), state the durable consequence and add a followable pointer — `see #1787`.

### Dependencies

- Never `pip install` globally. Add a runtime dependency with `uv add --package dsp-tools <pkg>`, a dev dependency
  with `uv add --dev <pkg>` (root `pyproject.toml`, shared by all packages); install with
  `uv sync --all-packages --all-extras --dev`.

### JSON Schema (project definition)

- The project-definition schema is `src/dsp_tools/resources/schema/project.json`.
- `src/dsp_tools/resources/schema/` at the repository root is a copy that keeps old schema URLs valid.
  Never edit it. After a change to a schema file, run `just sync-schema-copy`. CI runs `just check-schema-copy`.
- When a field accepts only a **fixed, known set of values**, model it as an `enum` (not a free `string` or
  a loose `pattern`) so validation fails client-side with an actionable message. Hard requirement, not a style choice.
- **IRI-valued fields get a `pattern`** even when not enumerable
  (precedent: `enabled_licenses` in `src/dsp_tools/resources/schema/project.json`).

## dsp-tools subsystem inventory (blast-radius reference)

The map of the whole suite: when you do **feature work**, a change usually has to fan out across several of
these subsystems. Use the **`change-blast-radius`** skill to walk this inventory against your change —
before you start (to plan) or against a drafted diff (to audit) — so nothing is silently missed, the way
`excel2json` was missed when `data_license` was added. This table is the single source of truth the skill
and reviewers reuse; keep it current when a subsystem is added, moved, or renamed.

| Subsystem | Path | Role & cross-cutting wiring |
| --- | --- | --- |
| CLI | `src/dsp_tools/cli/` | Command wiring in **three places**: `create_parsers.py` (argparse), `call_action.py` (dispatch), `call_action_files_only.py` (thin file-only wrappers). A new command touches all three. |
| clients | `packages/dsp-vre/src/dsp_vre/clients` | Generic, reusable HTTP clients (no retry loops). |
| create | `src/dsp_tools/commands/create/` | JSON project file → server. Pipeline `parsing/` → `models/` → `serialisation/` → `create_on_server/`. Legal metadata (`data_license`, …) is sent via `LegalInfoClient`; `enabled_licenses` via the create payload. |
| get | `src/dsp_tools/commands/get/` | Server → JSON project file (round-trip). Project modelling in `legacy_models/project.py`; permissions in `get_permissions.py`. |
| excel2json | `src/dsp_tools/commands/excel2json/` | Excel → JSON project file. Project metadata in `models/json_header.py` + `json_header.py`. **`_sort_project_dict` in `project.py` raises `UnreachableCodeError` on any key not in its `ordered_keys` list** — a new top-level field must be added there or it errors at runtime. This is where `data_license` was missed. See `excel2json/CLAUDE.md` ("Column Processing Pattern"). |
| validate-data | `src/dsp_tools/commands/validate_data/` | SHACL validation before upload. New RDF-mapped properties must be threaded through the pipeline and get an explicit cardinality in `resources/validate_data/api-shapes.ttl`. Adding a shape → use the `add-shacl-shape` skill. |
| xmlupload | `src/dsp_tools/commands/xmlupload/` | XML data → server. `make_rdf_graph/`, `models/processed/`, `prepare_xml_input/`, `xmlupload.py`. |
| resume-xmlupload | `src/dsp_tools/commands/resume_xmlupload/` | Continues an interrupted `xmlupload` from the pickled `UploadState`. Calls `execute_upload` and the upload clients of `xmlupload`, so a change to `execute_upload.py`, `upload_state.py`, `upload_clients.py` or `upload_config.py` reaches it. A new field in `UploadState` or in a class it holds needs a default `= <immutable value>`, not `default_factory`: unpickling does not call `__init__`, so old pickles fail on the field otherwise. |
| ingest-xmlupload | `src/dsp_tools/commands/ingest_xmlupload/` | XML data → server in three steps, with a bulk data import. `upload_files/` (`upload-files`), `ingest_files/` (`ingest-files`), `create_resources/` + `bulk_import/` (`ingest-xmlupload`), `delete_data_import.py` (`delete-data-import`). Builds its payload from `xmlupload` code (ADR 0006): the shared symbols are under "Consumers Outside This Command" in `xmlupload/CLAUDE.md`. |
| other commands | `src/dsp_tools/commands/` | `id2iri`, `update_legal`, `mapping`, `migration`, `start_stack` / `stop_stack`, and the deprecated `excel2xml`. |
| xmllib (public API) | `src/dsp_tools/xmllib/` | Public library for programmatic XML creation. Must not import dsp-tools internals, except shared constants and data-format utilities from `utils/` (ADR 0002). Exports live in `xmllib/__init__.py`. |
| utils / xml parsing | `src/dsp_tools/utils/` | Shared stateless helpers; XML parsing in `utils/xml_parsing/`. All HTTP goes through `packages/dsp-vre/src/dsp_vre/clients/request_utils.py`. |
| schema | `src/dsp_tools/resources/schema/` | `project.json`, `properties-only.json`, `resources-only.json`, `lists-only.json` (project definition) and `data.xsd` (XML data file). |
| dsp-vre | `packages/dsp-vre/` | Separate package: the Python client library for the DSP-API. It holds the HTTP clients (`dsp_vre.clients`), their exceptions and `request_utils`. dsp-tools depends on it through the uv workspace. Must not import `dsp_tools` (ruff `TID251`). No file formats. A feature that changes server interaction also lands here. |
| docs | `docs/` | User-facing docs (mkdocs). Whether and where to update them is gated by the **`update-docs`** skill. |
| test data + tests | `testdata/`, `test/` | `test/unittests`, `test/integration`, `test/e2e`, `test/legacy_e2e`. Prefer extending the systematic project/XML over new fixtures; register shortcodes in `testdata/USED_SHORTCODE_SHORTNAMES.md`. E2E needs the **three-place wiring** (test dir + `just` recipe + `tests-e2e.yml` job). |
| external: `0854-daschland-scripts` | <https://github.com/dasch-swiss/0854-daschland-scripts> | DaSCH's **demo importer** (separate repo → separate PR). Depends on `dsp-tools` + the public `xmllib` API, with its own project ontology + generated XML. May need a companion PR when a change touches **`xmllib`, `excel2json`, `create`, or `xmlupload`** — **not** for validate-data-only changes. `change-blast-radius` flags it only; it does not trace it. |

The recurring cross-cutting rules that go with this map — the **e2e three-place wiring**, the JSON-schema
**`enum`/`pattern`** rules, the **`default_*` prefix**, and **RDF-mapped property → validate-data**
threading — are detailed in the sections above and under "Testing Conventions" below.

## Testing Conventions

- **Every feature is tested.** Logic (parsers, serialisers, mappers, validators) gets unit tests;
  user-facing behaviour gets an integration/E2E round-trip. "It compiles / runs" is not coverage.
- Work test-first: write a failing test, see it fail, make it pass, then refactor with the tests green.
- Assertions are bare — no custom messages. Pytest reports enough on failure.
  Correct: `assert "id" in nodes[0]`. Incorrect: `assert "id" in nodes[0], f"..."`.
- **RDF-graph tests assert the *whole* graph, not just the triple under test.** When a test builds a graph
  (e.g. `_add_one_resource`, `_make_resource`), assert every triple that should be present (type, label,
  `attachedToProject`, the value(s) …) — asserting only the one new triple hides regressions in the rest.
- Test locations: unit → `test/unittests/`; integration → `test/integration/`; E2E (testcontainers) →
  `test/e2e/`; legacy E2E (needs a running stack) → `test/legacy_e2e/`.

### Test data (`testdata/`)

- **Prefer extending the systematic test data over adding a new project file.** The systematic project
  (`testdata/json-project/systematic-project-4123.json` +
  `testdata/xml-data/test-data-systematic-4123.xml`)
  is meant to exercise *all* features. Add a new feature there rather than creating a dedicated
  `feature-XXXX.json/.xml`, to avoid an abundance of near-duplicate test files.
- **Shortcodes and shortnames are registered.** Every project shortcode/shortname used in e2e test data is
  listed in `testdata/USED_SHORTCODE_SHORTNAMES.md`; they must be unique. Add an entry when you introduce one,
  and follow the file-naming convention recorded there:
    - project JSON: `[shortname]-project-[shortcode].json`
    - XML data: `[free-to-choose]-[shortcode].xml`
    - invalid-project shortcodes start with `F`.
- **`validate-data` test data covers all paths — happy *and* error.** For a validation feature, add both a
  conforming case and a violating case (see the `*_correct.xml` / `*_violation.xml` pairs under
  `testdata/validate-data/core_validation/`). The mandatory test-data conventions for a new SHACL shape
  are in `src/dsp_tools/commands/validate_data/CLAUDE.md` (section "Test-data conventions").
- **A new value type has a value-type violation test.** Add a resource to
  `testdata/validate-data/core_validation/value_type_violation.xml` that uses a different value element on a
  property of the new type (rule 9 of the "Test-data conventions").

### E2E wiring

- **E2E tests are not auto-discovered by CI.** Each e2e command suite is wired explicitly in three places:
  a test directory under `test/e2e/commands/`, a `just e2e-test-<command>` recipe in the `justfile`, and a
  matching job in `.github/workflows/tests-e2e.yml`. A new e2e test not registered in all three silently never runs.
- **One `just` e2e recipe per test file / logical group** — do not append an unrelated test file to an
  existing recipe. Isolated recipes make it possible to re-run just the failing suite.
- **A new GitHub workflow is not a required check automatically.** Adding a workflow only makes it run; it
  does not gate merging. A repo admin must mark it as a required status check in the repo settings (branch
  protection / rulesets). Agents and tools cannot change repo settings — flag this step to the user when
  adding a workflow.

## Commit Conventions

Follow [Conventional Commits](https://www.conventionalcommits.org/), enforced by the "Check PR Title"
workflow — check recent `git log` for the prevailing style. Common prefixes in this repo: `feat:`, `fix:`,
`chore:`, `docs:`, `test:`, `refactor:`, `build:`. Breaking changes use `!`.
The repo squash-merges, so the PR title becomes the commit subject on `main`.
A PR title whose type is not `chore`, `refactor`, `docs`, `test` or `fix` must end in a Linear ticket,
for example `feat: add a geolocation value (DEV-1234)`. The same workflow checks this.

## Reviewers & Git History

Before you open a PR, read `main`'s `git log` and the recently merged PRs (`gh pr list --state merged`).
Use them for two things:

- Confirm the commit and PR-title conventions above. Where they leave an edge case open, the history decides.
- Find the reviewers: the people who recently authored the files that the PR touches
  (`git log --format='%an' -- <path>`, `git blame <path>`).

The repo keeps no `CODEOWNERS` file by decision: GitHub would request a review from the listed owners
on every PR, with no way to stop it. So git history is the reviewer signal.
Run `git config blame.ignoreRevsFile .git-blame-ignore-revs` once per clone,
so that `git blame` skips the commits that only reformat code.

## Before committing

- `just lint` is clean. It runs every linter in the `lint` recipe of the `justfile`, mypy and vulture included.
- Relevant tests pass (`just unittests` / `just integration-tests` / `just e2e-tests`).
- All markdown complies with `.markdownlint.yml`.
- Update the relevant `CLAUDE.md` (at the repository root, of the package, or per module) when behaviour or
  structure changes, and update `CONVENTIONS.md` / `REVIEW.md` when a convention itself changes.

## Where to go for depth

- **"dsp-tools subsystem inventory (blast-radius reference)"** (this file) — the cross-suite touch-point
  map; walk it with the `change-blast-radius` skill on any feature work.
- `CLAUDE.md` at the repository root — repository overview, commands, architecture.
- `ARCH-MAP.md` — component-level dependency graph and boundary rules; load on demand for import-level
  blast-radius and boundary questions (a different concern from the subsystem inventory above).
- `CONTEXT.md` — the project's domain vocabulary.
- `docs/adr/` — architectural decision records.
- `src/dsp_tools/utils/CLAUDE.md` — utils-vs-commands boundary rules.
- `src/dsp_tools/commands/create/CLAUDE.md` — the `create` pipeline in detail.
- `src/dsp_tools/xmllib/CLAUDE.md` — xmllib public-API layering.
- `docs/developers/` — developer documentation (mkdocs).
- `docs/developers/architecture/error-handling.md` — exception hierarchy and catch-vs-fail rules.
- `testdata/USED_SHORTCODE_SHORTNAMES.md` — the shortcode/shortname register.
