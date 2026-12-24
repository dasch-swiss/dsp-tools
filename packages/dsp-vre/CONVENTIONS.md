# Conventions of dsp-vre

Agent reference card for the **work phase** of the package `dsp-vre`. Pair with `REVIEW.md` (review phase).
The vocabulary is in `CONTEXT.md`. The decisions about the interface are in `docs/developers/adr/`.
The HTTP clients follow `src/dsp_vre/clients/CLAUDE.md`.

Paths are relative to `packages/dsp-vre/`.
A path that starts with `packages/` or `.github/`, and the file `justfile`, are at the repository root.

## Stack

Python 3.12+, `uv` for environments and dependencies, `just` as task runner. Linting: `ruff` (format + check),
`mypy` (strict), `markdownlint`, `vulture`. Tests: `pytest`. Line length: 120.
Docs: mkdocs with mkdocstrings (`mkdocs.yml`).

## Versioning

The package is in a 0.x version. Each release can break the interface (`README.md`, `docs/index.md`).

- Remove or rename a public name directly. Do not add a `DeprecationWarning`, an alias or a shim.
- Do not write "deprecated", "formerly", "removed in" or "renamed from" in code, docstrings or docs.
- `CHANGELOG.md` is the only record of a change. release-please writes it. Do not edit it.
- The `!` in the PR title of a breaking change is optional.

## Docs

To write or change docs, follow the skill `vre-docs` (`.claude/skills/vre-docs/SKILL.md` at the repository root).

The docs are of three classes:

1. The nav docs (`docs/user/`, `docs/developers/`, `docs/index.md`) show the code as it is.
    - Do not write history: no "previously", "now", "was changed to".
    - Show a planned feature only in a "Not Supported Yet" section or a "Planned" note.
    - Update them in the same change as the public interface or the structure of the internal modules.
    - The user docs follow the domains. The developer docs hold the diagrams of the plans and the conversions.
2. The ADRs (`docs/developers/adr/`) record decisions. Change or retire a record per the dune ADR lifecycle.
3. The design docs (`docs/create-interface.md`, `docs/create-usage.md`) are proposals.
   When the design is implemented, delete the design doc or fold it into the nav docs.

A workflow page in `docs/user/workflows/` has a mermaid diagram and a minimal example script.

A Python code block of a nav doc is a script in `docs/examples/`. The page embeds it with `{% include %}`.
`just ruff-check` and `just mypy-vre` check the script. No test runs it.

Explain a public name one time, in its docstring. A `:::` directive renders it. The other pages link to that page.
The directive names the public path, one directive for each name, for example `::: dsp_vre.vre_permissions.create_users`.
The prose of a page states only what applies to more than one name.
A name that all domains use is on a page in `docs/user/working-with-dsp-vre/`.

- A docstring has no `Examples:` section. An example is a checked script in `docs/examples/`.
- Link to a page with a relative Markdown link, for example `[Results](results.md)`.
  Link to a public name with autorefs, for example `` [`Failure`][dsp_vre.vre_results.Failure] ``.
  The identifier is the public path, in the `vre_*` module that exports the name.
  The strict build fails on a link that does not resolve.
- Mandatory: each mention of a public name links to its reference, on each page and in each rendered docstring.
  This includes a call (`` `part_of(target=...)` ``), an enum member (`` `Visibility.PUBLIC` ``) and
  a name with its module (`` `vre_texts.label` ``). Exceptions: the heading of the object, a self-reference in its
  own docstring, and a code block.
  A public name that is also the name of a parameter or a field, for example `label` or `project`,
  links only as a call or with its module.
  `just vre-docs-links` adds the links. `just vre-docs-links-check` checks them, in `just lint` and in CI.
- Use `!!! note` for extra information. Use `!!! attention` if the user can get incomplete or wrong data.

A `:::` directive keeps the heading level of `mkdocs.yml`: the objects are h4, their members h5.
`toc_depth: 4` lists the functions and classes in the sidebar, but not their methods and fields.

A user page puts the public names under these h2 headings:

- `## Factory Functions`: only the functions that build and return one input object. They do not call the server.
- `## Server Operations`: the functions that call the server.
- `## Dataclasses`: the dataclasses, the enums and the type aliases.

### Writing Style

The docs, the docstrings and the messages for the user follow ASD-STE100 (Simplified Technical English).
The rule does not apply to code, names, paths and commands.

- Write a maximum of 20 words in a sentence of an instruction, and 25 words in a description.
- Write one topic in a sentence, and one instruction in a sentence.
- Use the simple tenses: present, past, future and the imperative. Do not use "have done", "is doing" or "must be".
- Use the active voice. Use the passive voice only in a description, if the agent is not known.
- Write an instruction in the imperative: "Run the check", not "You should run the check".
- Write the condition first: "If the project exists, skip it".
- Use one term for one concept, from `CONTEXT.md`. Do not change it for variety.
- Use short, common words. Write "for example" and "that is", not "e.g." and "i.e.".
- Write no semicolon. Write two sentences.
- Write a noun group of a maximum of three words.
- Do not use "it", "this" or "they" if more than one noun can be the subject. Write the noun again.
- Start a list with a sentence that ends in a colon. Keep all items of one list of one kind.
- Write each fact one time. Write no filler and no praise.

## Structure

- `dsp_vre` never imports `dsp_tools` (ruff `TID251`, `test/unittests/test_no_dsp_tools_import.py`).
- The package has no file formats: it does not parse or write JSON project files, XML data files or Excel files.
  Input and output are Python objects.
- The public modules are the packages `vre_*` (ADR 0001, "Import Paths").
  Each holds only an `__init__.py` that re-exports names from the internal modules and lists them in `__all__`.
  A name is in one public module only. `test/unittests/test_public_modules.py` checks the names.
- Each other module starts with an underscore, at the top level of `dsp_vre`. The files below it keep plain names.
- An internal domain package has these kinds of modules. A module never mixes them:
    - The dataclasses and enums are in its `models/` package, for example `ClassName` in `_models/names.py`.
    - The factories are in the module above it, for example `class_name` in `_names.py`.
    - The operations are in its `operations.py`, for example `create_or_skip_groups` in `_permissions/operations.py`.
    - The primitives are in its `primitives.py`, or in the modules of its package `primitives/`,
      for example `read_project` in `_project/primitives.py`.
    - The checks of the complete input are in a module of their own, for example `_data_model/validation.py`.
- Only an `operations.py` or another primitive imports a primitive. No `vre_*` module exports one.
- `_core/` holds what all domains share: the results, problems, exceptions and the report (`_core/models/`),
  the run of the steps (`run.py`), and the requests (`http.py`, `refusals.py`).
  Only the primitives and the login import `http.py` and `refusals.py`.
- `_serialisation/` converts the input into the requests. It sends no request.
  Only an `operations.py` or a primitive imports it.
- `test/unittests/test_conventions.py` checks the rules for the imports of primitives, `_core/` and `_serialisation/`.
- Each class of `_serialisation/` or of `_core/` is in its `models/` package, for example `_serialisation/models/`.
  The other modules hold functions.
- The fixed IRIs and prefixes of the server (built-in groups, licenses, `knora-api`) are in `src/dsp_vre/_constants.py`.
  Import them from there.
- Each function or regex that builds or parses an IRI is in `src/dsp_vre/_iris.py`, for all internal modules.

## Public Interface

The public interface is:

- The modules `vre_session`, `vre_project`, `vre_permissions`, `vre_data_model`, `vre_controlled_vocabularies`,
  `vre_results` and `vre_texts`, and the names in their `__all__`.

`clients/` is not public: only dsp-tools uses it. The rules of this section do not apply to `clients/` and
`_serialisation/`, which can hold mutable dataclasses and lists.

### Dataclasses and factories

- Each public dataclass is frozen. A collection field is a `tuple`, never a `list` or a `dict`.
- The user builds input only with factories. The parameters of a factory are keyword-only and mirror the fields
  of its dataclass, with the same defaults. Add each factory to `FACTORIES` in
  `test/unittests/test_factory_signatures.py`.
- Each input dataclass checks the types of its fields at runtime with `_models/_type_check.py`.
  A wrong type raises `TypeError` when the user builds the item.

### Operations (ADR 0001)

`_core/` holds the result model of ADR 0001: `Result`, `Report` and `run_steps`. Each operation uses it.

- An operation returns a result for each runtime condition. It raises only for a programming error.
- The name has the verb first, then the variant, then the object: `create_or_skip_users`.
  Each way to treat an item that exists is an operation of its own, never a parameter.
- `validate_<object>` does each check that the operation that writes the object does before its first write.
  It writes nothing and needs no right. The two operations share the code of the checks and of the plan.
  Its success tells what a run would do, and only what the reads show.
  `test/unittests/test_conventions.py` checks that it reaches only primitives that read.
- An operation that writes takes a sequence for each kind of item, also for one item.
- The docstring of a skip or a verified variant tells what the operation compares.
- The input refers to other items by name. The input has no IRI, route, JSON-LD or API version.
  The result holds the IRIs (principles 2, 4).
- A visibility does not refer to a group (principle 9).
- A planned option of an operation that exists is accepted in the input. The operation returns a
  `NotSupportedYet` problem, for example in `_data_model/unsupported.py`. A planned operation has no stub in the
  code: the docs list it under "Not Supported Yet".

### Operations and Primitives

- An operation returns a `Result`. Its signature names the success type and each kind of problem.
- An operation that writes validates the input, makes one plan with all its steps (`Step`), and gives the plan to
  `run_steps`. It gets a `Report`.
  If the outcome of the first write decides which steps the plan has, the operation sends this write before the plan.
  Its step then returns the outcome, or raises the defect.
- A step does at most one write, with one primitive. It can also read. It sends no write
  if a read found the item.
- A step names each step that it needs in `needs`. The order of the steps alone protects nothing.
- A step passes a value to a later step only with `KnownValues`. A step also works without the known value.
- Each other request of an operation, for example a read before the plan, is in `read_or_stop`.
  Thus no defect leaves an operation as an exception.
- A primitive takes one item, does one write and returns one `Result`. It returns each problem and raises each defect.
- A primitive writes first, and reads only after a refusal, with the functions of `_core/refusals.py`.
  It reads a handle, a version or a position before the write only if the caller passes none.
- A primitive is strict: an item that exists is `AlreadyExists`. The operation treats it with `skip_existing` or
  `treat_existing`.
- A primitive sends each request with `call`, reads JSON only with `JsonObject`, and wraps each other parser in
  `reading`. An answer that it cannot read is then `MalformedAnswerError`.
- Do not write a retry in a primitive or an operation.
- A kind of problem is a final class with `to_error()`, in `_core/models/problems.py`.
  Its exception is in `_core/models/errors.py`: the name of the kind with the suffix `Error`.
- A problem that says "the item exists, but differs from the input" is a specific kind with the name `<What>Mismatch`,
  for example `UserMismatch`. There is no general kind for this category.
- A new kind of defect is a subclass of a category, for example of `InternalError`.

### Vocabulary

Public names, docstrings, docs and messages use only the terms of `CONTEXT.md`.
Do not use the terms of the DSP-API that it lists under _Avoid_, for example "ontology", "list" or
"permission level".

### Docstrings

mkdocstrings renders the docstrings of the public interface as user docs.

- Each public module, factory, operation, dataclass and enum has a docstring.
  Ruff `D100`, `D101` and `D103` check it. `clients/` and the internal modules are exempt.
- A docstring uses only user terms. It does not name IRIs, routes, JSON-LD, DSP-API classes or dsp-tools
  commands.
- The docstring of a function or a method in a rendered module has an `Args:` section for each parameter
  and a `Returns:` section. The docstring of a class has an `Attributes:` section for each dataclass field
  or enum member. No types in these sections: the signature has them. `just vre-pydoclint` checks it.
  It checks each module that defines a name with a `:::` directive in `docs/`, and skips the private functions.
- The docstring of an operation states the precondition (for example "The project must exist") and what counts as
  an existing item. The Results page states the rules of all operations.
- Each name in the `__all__` of a `vre_*` module has a `:::` directive on the page of its domain in `docs/user/`.
- Mandatory: each type in a rendered `Args:`, `Returns:` or `Attributes:` table links to its docs.
  A type links only if a page renders it: a class, an enum or a `type` alias with a docstring below it.
  After `just vre-docs-build`, `site/` has no `<span title="dsp_vre....">` for a class or a type alias.
  Exceptions: a type parameter such as `P`, the internal class `Login`, and the names of `dsp_vre.clients`.

## Logging, Messages and Errors

- Log only with the standard `logging` module. Do not use loguru (ruff `TID251`) or `print`.
- The module loggers are children of the logger `dsp_vre`. The caller configures handlers, formats and files.
- A notice for the user of a long operation (for example a retry) goes only through `notify(logger, msg)` in
  `src/dsp_vre/clients/request_utils.py`, to the logger `dsp_vre.notices`.
- Messages and exceptions do not name dsp-tools commands. dsp-tools adds such hints where it catches the exception.
- Each exception of `clients/` subclasses `DspVreUserError` (the user can solve the problem) or
  `DspVreInternalError` (the user cannot). Both subclass `DspVreBaseError`.
- Each exception of `_core/` subclasses `ExpectationFailedError` (a problem) or a category of `DefectError` (a defect).
- Do not import the exceptions of dsp-tools.

## Code

- Put behaviour in stateless functions. Use classes only to bundle data, with `@dataclass`.
- Annotate all code. mypy runs strict, with `warn_unreachable`.
- Use the `regex` package for regular expressions, never the standard-library `re`. This holds for tests too.
- Use modern Python syntax.
- Put an import that only type annotations need under `if TYPE_CHECKING:`.
  Use the guarded names only in annotations: a runtime use raises `NameError`.
- The name of an exception class ends in `Error` (ruff `N818`).
- A name that only dsp-tools or a Protocol uses goes into `.vulture_whitelist.py`.

### Naming

Names are evergreen: never `new`, `improved` or `enhanced`. This holds in prose as much as in identifiers.
Name what a thing is, not when it came.

### Comments

- A comment states what the reader must not break, never what the session discovered. Test: is it still true and
  useful for someone who never saw the change that added it?
- Keep: an invariant that a reader would otherwise break, a non-obvious third-party contract, the contract of the
  public interface. One or two sentences each.
- Move out: what a change fixed or what a test caught goes in the commit body or the PR. A rejected alternative
  goes in a docs page or an ADR, with one line and a link in the source.
- Delete: a restatement of the code below, history ("previously", "now uses", "was changed to"), a REQ id, a user
  story or a plan-phase reference. A `TODO` without an issue id belongs in the tracker.
- A "why" longer than about five lines belongs in a file. The comment becomes a pointer to it.
- Write a claim about the outside world (DSP-API, a third-party library) with a date or a link:
  `As of <month year>, …`. An undated "currently" cannot be checked.
- Do not flip the tense to remove history: state why the code has to be this way, or delete the sentence.

The rule binds every format: `.py`, `.toml`, CI yaml and the docs.

## Tests

- Work test-first: write a failing test, see it fail, make it pass, then refactor with the tests green.
- Test every feature. "It runs" is not coverage.
- Write bare assertions, with no custom message.
- The unit tests are in `test/unittests/`. Run them with `just vre-unittests`.
- An operation test compares the whole result with `==`, never one field.
- A unit test of an operation replaces the primitives in the module of the operation.
  A unit test of a primitive uses `requests_mock` for the answers of the server.
- Each problem type that an operation can return has a unit test that triggers it.
- Each public operation runs at least one time against a server in an e2e test. The e2e tests are in
  `packages/dsp-tools/test/e2e/commands/project/test_vre_set_up_project.py`, because the testcontainers set-up is
  in dsp-tools.
- Patch a name in the module that uses it, not in the module that defines it.

## Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/) with the scope `dsp-vre`, for example
`feat(dsp-vre): add create_users`. The "Check PR Title" workflow checks the PR title.
The repository squash-merges, so the PR title becomes the commit subject on `main`.
A PR title whose type is not `chore`, `refactor`, `docs`, `test` or `fix` ends in a Linear ticket,
for example `feat(dsp-vre): add create_users (DEV-1234)`.
The branch name starts with `vre/`.

Find the reviewers in the git history: the people who recently changed the files of the PR
(`git log --format='%an' -- <path>`).

## Before Committing

- `just lint` is clean.
- `just vre-unittests`, `just mypy-vre` and `just vulture-vre` pass.
- `just vre-docs-build` passes, if the docs or a docstring of the public interface changed.
- Update `CLAUDE.md`, `CONTEXT.md` or the docs when the structure, a term or the behaviour changes.
  Update this card and `REVIEW.md` when a convention changes.
