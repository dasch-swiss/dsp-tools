# Code Review Checklist of dsp-vre

Agent reference card for the **review phase** of the package `dsp-vre`. Pair with `CONVENTIONS.md` (work phase).
Flag each item that a change violates. Each item names the section of `CONVENTIONS.md` that holds the rule.
Paths are relative to `packages/dsp-vre/`.

## Always Check

### Build and history

- [ ] `just lint`, `just vre-unittests`, `just mypy-vre` and `just vulture-vre` pass ("Before Committing")
- [ ] The PR title follows Conventional Commits with the scope `dsp-vre` ("Commits")
- [ ] `CLAUDE.md`, `CONTEXT.md`, this card or `CONVENTIONS.md` changed if the structure, a term or a convention
      changed ("Before Committing")

### Versioning and docs

- [ ] No `DeprecationWarning`, alias or shim for a removed or renamed name ("Versioning")
- [ ] No "deprecated", "formerly", "removed in" or "renamed from" in code, docstrings or docs ("Versioning")
- [ ] The nav docs show the code as it is, with no history ("Docs")
- [ ] A change of the public interface or of the internal structure updates the nav docs in the same PR ("Docs")
- [ ] A planned feature is only in "Not Supported Yet" or a "Planned" note ("Docs")
- [ ] A Python code block of a nav doc is an included script in `docs/examples/` ("Docs")
- [ ] A public name is explained one time, in its docstring. Other pages link to it ("Docs")
- [ ] A docstring has no `Examples:` section ("Docs")
- [ ] The docs, docstrings and user messages follow ASD-STE100: short sentences, simple tenses, active voice,
      one term for one concept ("Writing Style")
- [ ] A workflow page has a mermaid diagram and a minimal example script ("Docs")
- [ ] `!!! attention` marks each risk of incomplete or wrong data. `!!! note` holds only extra information ("Docs")
- [ ] `## Factory Functions` renders only factory functions. A function that calls the server is under
      `## Server Operations` ("Docs")

### Structure

- [ ] No import of `dsp_tools`, and no file format ("Structure")
- [ ] A module holds only one kind: dataclasses, factories, operations, primitives or checks ("Structure")
- [ ] A new public name is in the `__all__` of one `vre_*` module and in `test_public_modules.py` ("Structure")
- [ ] A new module is internal: its name at the top level of `dsp_vre` starts with an underscore. A new top-level
      module is in the `banned-api` list of `packages/dsp-tools/pyproject.toml` ("Structure")
- [ ] Only an `operations.py` or a primitive imports `_serialisation/` or a primitive ("Structure")
- [ ] Each class of `_serialisation/` or of `_core/` is in its `models/` package ("Structure")
- [ ] A fixed IRI is in `_constants.py`. A function or regex that builds or parses an IRI is in
      `_iris.py` ("Structure")

### Public interface

- [ ] A public dataclass is frozen, its collections are `tuple`, and it checks its types with
      `_models/_type_check.py` ("Dataclasses and factories")
- [ ] A new factory has keyword-only parameters that mirror its dataclass, and it is in `FACTORIES` of
      `test/unittests/test_factory_signatures.py` ("Dataclasses and factories")
- [ ] A new or changed operation returns a `Result` and is built on primitives and `run_steps`, not on `clients/`
      ("Operations and Primitives")
- [ ] An operation returns a result for each runtime condition. No exception of a client and no defect leaves it
      ("Operations", "Operations and Primitives")
- [ ] The plan holds each step, and each step names all steps that it needs ("Operations and Primitives")
- [ ] A primitive does one write, is strict, raises defects, and reads only after a refusal
      ("Operations and Primitives")
- [ ] A new kind of problem is final and has one exception ("Operations and Primitives")
- [ ] The name of an operation tells how it treats an item that exists. No parameter does ("Operations")
- [ ] The docstring of a skip or a verified variant tells what the operation compares ("Operations")
- [ ] A `validate_<object>` operation shares its checks and its plan with the operation that writes. Its docstring
      tells what it cannot find ("Operations")
- [ ] The input has no IRI, route or JSON-LD. Items refer to each other by name ("Operations")
- [ ] A planned option returns `NotSupportedYet`. A planned operation has no stub ("Operations")
- [ ] Public names, docstrings, docs and messages use only the terms of `CONTEXT.md` ("Vocabulary")
- [ ] Each public name has a docstring in user terms. An operation docstring states the precondition and what
      counts as an existing item ("Docstrings")
- [ ] The `Args:`, `Returns:` and `Attributes:` sections describe the parameter, the field or the member,
      not only repeat its name ("Docstrings")
- [ ] A new public name has a `:::` directive with its public path in `docs/user/` ("Docstrings")
- [ ] Mandatory: each mention of a public name, in a page or a rendered docstring, links to its reference ("Docs")
- [ ] Mandatory: each type in the rendered docs links to its docs. A new class, enum or `type` alias is rendered
      and has a docstring ("Docstrings")

### Logging, messages and errors

- [ ] Logging only with `logging`. A notice only with `notify()` ("Logging, Messages and Errors")
- [ ] No message names a dsp-tools command ("Logging, Messages and Errors")
- [ ] A new exception ends in `Error`. In `_core/`, it subclasses `ExpectationFailedError` or a category of
      `DefectError`, in `clients/` `DspVreUserError` or `DspVreInternalError`
      ("Logging, Messages and Errors")

### Code

- [ ] Behaviour is in stateless functions. Classes only bundle data ("Code")
- [ ] `regex`, not `re`. Full type annotations ("Code")
- [ ] Names are evergreen, in prose and in identifiers ("Naming")
- [ ] Added and changed comments follow "Comments", in every format

### Tests

- [ ] Each new behaviour has a test. Assertions are bare ("Tests")
- [ ] An operation test compares the whole result and replaces the primitives in the module of the operation
      ("Tests")
- [ ] Each problem type that a new or changed operation returns has a unit test ("Tests")
- [ ] A new public operation runs in the e2e test ("Tests")

### Clients

- [ ] A change in `src/dsp_vre/clients/` follows `src/dsp_vre/clients/CLAUDE.md`

## Skip

- Formatting-only diffs (`just lint` enforces them)
- `CHANGELOG.md` and version-bump commits (release-please writes them)
- The internal models of `_serialisation/` and of `clients/` for the rules of "Public interface"
