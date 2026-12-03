# Code Review Checklist

Agent reference card for the **review phase**. Pair with `CONVENTIONS.md` (work phase).
Flag anything below that a change violates.

## Always check

### Build & history

- [ ] `just lint` passes (every linter in the `lint` recipe of the `justfile`, mypy and vulture included)
- [ ] All new code is fully type-annotated
- [ ] Relevant tests pass and cover the change (unit for logic, integration/E2E for user-facing behaviour)
- [ ] Commits and PR title follow [Conventional Commits](https://www.conventionalcommits.org/) — style
      matches recent `git log`
- [ ] Relevant `CLAUDE.md` files updated when behaviour/structure changed; `CONVENTIONS.md` / `REVIEW.md`
      updated when a convention changed

### Architecture & code

- [ ] **Feature work:** the change's full blast radius was mapped — every subsystem the change kind touches
      is addressed, none silently skipped (the `excel2json`/`data_license` class of miss). See the
      "dsp-tools subsystem inventory" in `CONVENTIONS.md` / the `change-blast-radius` skill
- [ ] A hard-to-reverse, boundary-crossing decision (new cross-component dependency, a rejected alternative,
      a deliberate deviation from `ARCH-MAP.md`'s stated boundary rules) has an ADR in `docs/adr/`
- [ ] No command imports from another command — shared logic is in `utils/`, shared HTTP routes in `clients/`
- [ ] Behaviour lives in stateless functions; classes only bundle data (`@dataclass`)
- [ ] A catch around a client call uses `ANY_DSP_ERROR` / `ANY_USER_ERROR`, not `BaseError` / `UserError` alone
- [ ] HTTP goes through `dsp_vre/clients/request_utils.py` (no raw requests, no retry rule outside it except
      the one `CONVENTIONS.md` names; a write is retried only if the server cannot have processed it)
- [ ] The HTTP call takes only values from the logged `RequestParameters` (`params.url`, `params.timeout`, …),
      not local variables or constants
- [ ] `pathlib.Path` used throughout — no `os.path`, no paths passed as strings
- [ ] Names are evergreen (no `new`/`improved`/`enhanced`), in prose as well as identifiers — not
      "the new format" for something that will simply be the format once the migration ends
- [ ] Added and changed comments follow `CONVENTIONS.md` -> "Comments", in every format and not only
      `.py`. That section carries the bar, the three carve-outs that are not findings, and the
      delete-by-default tie-break; check against it rather than against a copy kept here
- [ ] No redundant conversions — e.g. don't wrap an already-`list` value in `list(...)`; don't re-parse /
      re-iterate a structure that is already being iterated
- [ ] Control flow is as flat as the logic allows (early returns kept where they clarify; a helper that only
      applies to one branch lives in that branch, not the shared tail)
- [ ] xmllib does not import dsp-tools internals and has no knowledge of the JSON project file; the only
      exception is shared constants and data-format utilities from `packages/dsp-tools/src/dsp_tools/utils/`;
      user-facing
      docs and docstrings describe user input (XML elements, JSON fields), not xmllib internals
- [ ] Literals and constants that xmllib and other parts of dsp-tools both use live in a shared constants file
      in `packages/dsp-tools/src/dsp_tools/utils/`, not in an xmllib module or a command module
- [ ] A new xmllib `Resource.add_<value>` method family maps to one value type, or to one `gui_element` of
      `TextValue`, or to one XML file element (see `CONVENTIONS.md`)
- [ ] An xmllib value whose parts depend on a variant takes one public, frozen dataclass per variant,
      not an enum plus a tuple (see `CONVENTIONS.md`)
- [ ] New RDF-mapped properties are threaded through the validate-data pipeline and have an explicit
      cardinality in `api-shapes.ttl` (the generic resource shape is closed)
- [ ] A new `validate-data` check is a SHACL shape. A Python check (`validation/python_checks.py`) names its
      reason: SHACL cannot do it even with validation-only RDF, or SHACL performance is not acceptable
- [ ] A `sh:sparql` constraint does not reference `$this` inside `FILTER (NOT) EXISTS` (unbound there, scans everything)

### Naming

- [ ] Project-wide overridable values are named with the `default_*` prefix; directly applied values are not
      — renaming after merge is a cross-repo breaking change
- [ ] If a `default_*` value is not auto-applied in some flow (e.g. `xmlupload`), the user docs of that flow
      say so explicitly

### JSON Schema

- [ ] Fields with a fixed, known value set are modelled as `enum` in `resources/schema/project.json`
      (not a bare `string` or loose `pattern`)
- [ ] IRI-valued fields have a `pattern` (precedent: `enabled_licenses` in `project.json`)

### Tests

- [ ] **Every new feature/behaviour is actually tested — flag it when it is not.**
- [ ] Assertions are bare (no custom failure messages)
- [ ] RDF-graph tests assert the *whole* graph (type, label, `attachedToProject`, all values), not only the
      one new triple
- [ ] `validate-data` changes add **both** a conforming and a violating test case (happy + error paths)
- [ ] A new value type has a value-type violation case in `core_validation/value_type_violation.xml`
- [ ] New test data prefers extending the **systematic** test project over a new standalone `feature-XXXX`
      file; new shortcodes/shortnames are added to `packages/dsp-tools/testdata/USED_SHORTCODE_SHORTNAMES.md` and follow
      its
      file-naming convention (`[shortname]-project-[shortcode].json`, `[free]-[shortcode].xml`, invalid → `F…`)

### E2E wiring

- [ ] A new e2e command suite is registered in all three places: `packages/dsp-tools/test/e2e/commands/<command>/`,
      a `just e2e-test-<command>` recipe, and a job in `.github/workflows/tests-e2e.yml` — otherwise it
      silently never runs in CI
- [ ] E2E `just` recipes stay one-per-file/logical-group — a new e2e file gets its own recipe, not appended
      to an unrelated recipe
- [ ] A new GitHub workflow that should gate merging has been marked as a required status check in the repo
      settings (manual admin step — flag it in the PR if not yet done)

### Docs

- [ ] `packages/dsp-tools/docs/` (mkdocs) updated where user-facing behaviour or the XML/JSON format changed; statements
      about
      the same feature do not contradict each other across pages

## Skip

- Formatting-only diffs (enforced by `just lint`)
- `CHANGELOG.md` and version-bump commits (managed by release tooling)
- Generated / vendored files
