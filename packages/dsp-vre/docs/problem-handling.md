---
status: proposed
date: 2026-12-18
---

# Problem Handling in `dsp-vre`

## Summary

Each operation returns a `Result`. Its problems are one flat list of 27 kinds.
This document proposes four problem categories, one `Result` class with the problems grouped by category,
and problem kinds sorted by domain.
The decision: adopt this proposal, or keep the flat list.

## Pain Points

1. A caller needs more than 10 `case` statements to handle the problems of one operation.
2. The docs and the code do not say which kinds an operation can return.
3. Generic kinds (server, connection) and domain kinds (data model) are in one flat list of 27 kinds.
4. Each new operation or domain adds kinds to the same flat list. The problem grows with the code.
5. A caller must sometimes react, not only show the problems. For example, `create` in dsp-tools asks the
   user what to do if the project exists.

## Requirements

| ID  | Requirement                                                                                           |
| --- | ----------------------------------------------------------------------------------------------------- |
| R1  | A caller decides the reaction with a maximum of about 4 cases.                                        |
| R2  | A caller can find one specific kind, for example `AlreadyExists`.                                     |
| R3  | The kinds keep their typed fields for messages (`to_string()`, `to_dict()`).                          |
| R4  | A new kind does not change a signature and does not break a caller.                                   |
| R5  | No exception for errors of the server (ADR 0001).                                                     |
| R6  | The docs say which categories each operation can return.                                              |
| R7  | A user of one domain does not see the kinds of other domains.                                         |
| R8  | The docs stay short. A static check that a caller handles all kinds is not necessary.                 |
| R9  | One structure serves to show the problems and to react to them.                                       |
| R10 | The caller decides if a problem stops the run. The same problem can stop a run on a prod server only. |
| R11 | A caller knows if the operation wrote nothing.                                                        |

## Mixed Problems in dsp-tools

One run of a dsp-tools command often has problems that stop it, problems that need a reaction in the code,
and problems that it only shows:

| Command         | Stop the run                     | React in the code                                  | Show and continue                                     | Depends on the server                          |
| --------------- | -------------------------------- | -------------------------------------------------- | ----------------------------------------------------- | ---------------------------------------------- |
| `create`        | Input problems after the parsing | The project exists: ask the user, or exit (code 3) | Lists, groups, users, data models that fail. Circles. | The admin account check: an error on prod only |
| `validate-data` | Violations                       | None                                               | Warnings and info, according to `--severity`          | Warnings stop the run on prod only             |
| `xmlupload`     | An interruption                  | Save the state for `resume-xmlupload`              | Resources that fail. The list is shown at the end.    | None                                           |

Two findings:

- The caller decides if a problem stops the run (R10). dsp-vre says what happened, not how severe it is.
- `validate-data` groups its problems in a dataclass with fixed fields (`SortedProblems`).
  It reacts to the fields, and it prints them one after the other. This proposal uses the same pattern (R9).

## Prior Art

| Library                    | Approach                                                     | In this proposal         |
| -------------------------- | ------------------------------------------------------------ | ------------------------ |
| Stripe (Python)            | A few error classes under `StripeError`, with a `code` field | Categories               |
| boto3                      | Each modeled error is a subclass of `ClientError`            | Categories               |
| gRPC, Google AIP-193       | About 16 fixed codes, plus a `reason` and `metadata`         | Categories               |
| dsp-tools `validate-data`  | `SortedProblems`: one fixed field for each severity          | Grouped problems         |
| Swift SE-0413 typed throws | Typed errors only inside one module. Untyped is the default. | Not used                 |
| sled (Rust)                | Fatal errors apart from local errors                         | Not used: R5 excludes it |

## Proposal

### Four Categories

Each problem kind is a subclass of one category. The category says what the caller can do.

| Category              | Reaction of the caller                        | Kinds                                                                                                |
| --------------------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `InputProblem`        | Correct the input and run again.              | 19 kinds, for example `InvalidFormat`, `DuplicateName`, `NotSupportedYet`, `UnresolvedReference`     |
| `ConflictProblem`     | Decide: keep the item on the server, or stop. | `AlreadyExists`, `UserMismatch`                                                                      |
| `NotFoundProblem`     | Create the missing item first.                | `NotFound`                                                                                           |
| `ServerProblem`       | Try again later, or check the access.         | `ServerUnreachable`, `RejectedByServer`, `BadCredentials`, `MissingRight`                            |

`NotSupportedYet` is an `InputProblem`: the caller removes the feature from the input.
Its message says that dsp-vre is the cause, not the input.
No category exists for it, because the kind goes away when dsp-vre supports all features of its interface.
`UnsupportedByServer` is deleted: no operation returns it.

```python
@dataclass(frozen=True)
class InputProblem:
    """A problem of the input. Correct the input and run again."""


@dataclass(frozen=True)
class InvalidFormat(InputProblem):
    field: str
    value: str
```

`ProblemDetails` does not change. Its `detail` is a kind, thus also an instance of one category.

### Problems Grouped by Category

`ProblemGroups` has one fixed field for each category. A caller reacts to a field.
A loop over `ProblemGroups` gives all problems: category, then item. An empty `ProblemGroups` is false.

```python
@dataclass(frozen=True)
class ProblemGroups:
    """The problems of a result, one field for each category. Each field is sorted with `sort_problems()`."""

    input: tuple[ProblemDetails, ...] = ()
    conflict: tuple[ProblemDetails, ...] = ()
    not_found: tuple[ProblemDetails, ...] = ()
    server: tuple[ProblemDetails, ...] = ()

    def __iter__(self) -> Iterator[ProblemDetails]:
        return chain(self.input, self.conflict, self.not_found, self.server)

    def __len__(self) -> int:
        return sum(1 for _ in self)
```

A specific kind is in one small field, for example
`any(isinstance(problem.detail, AlreadyExists) for problem in result.problems.conflict)` (R2).

### One Result Class

`Result` is one class. It replaces `Success`, `PartialSuccess` and `Failure`.

```python
@dataclass(frozen=True, kw_only=True)
class Result:
    """The outcome of one operation. `problems` is empty if all items are written or exist."""

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    problems: ProblemGroups = ProblemGroups()

    @property
    def wrote_nothing(self) -> bool:
        return not self.created and not self.updated
```

The three old classes map to the fields:

| Old class        | One `Result`                                       |
| ---------------- | -------------------------------------------------- |
| `Success`        | `problems` is empty.                               |
| `PartialSuccess` | `problems` is not empty, `wrote_nothing` is false. |
| `Failure`        | `problems` is not empty, `wrote_nothing` is true.  |

A caller reacts with `if` statements. Thus it can react to more than one category of one result.
`wrote_nothing` keeps the information of `Failure` (R11).

### Skipped Items and Conflicts

An item that exists on the server is in `skipped` or in `problems.conflict`, never in both:

- `SkippedItem`: the item exists. The operation continues without a decision.
- `ConflictProblem`: the item exists, and the caller must decide. For example, `create` asks the user
  if it adds to the existing project (`AlreadyExists`).

A name of the input that exists on the server is `AlreadyExists`, a `ConflictProblem`.
`DuplicateName` stays an `InputProblem`: the name occurs more than once in the input.
Each kind has one category, thus one kind cannot mean both.

`skipped` is not a problem. A run after a partial write skips the items of the first run.
If `skipped` were in `problems`, each such run would have problems, and each caller would filter them out.

dsp-vre does not compare a skipped item with the input. The values on the server may differ.
For example, a class that exists gets no cardinalities from the input.
The docstring of `SkippedItem` and the problems page say this:

```python
@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """
    An item of the input that exists on the server. The run does not change it.

    The run does not compare the item with the input. The values on the server may differ,
    for example a class that exists gets no cardinalities. Check the item on the server.
    """

    context: Context
```

`to_string()` of a result (PR #2560) prints one section for each category that has problems.
A last section lists the skipped items:

```text
Input:
    Class 'Book': the label has no text in any language.
Conflict:
    Project '0801': the project exists.
Skipped (exists on the server, not compared with the input):
    Class 'Page'
```

### Kinds Sorted by Domain

The categories and the shared kinds stay in `vre_results`. Each domain module exports its own kinds.

| Module            | Kinds                                                                                                                                                                                                                                                    |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `vre_results`     | The 4 categories, `AlreadyExists`, `NotFound`, `DuplicateName`, `UnresolvedReference`, `NotSupportedYet`, the server kinds                                                                                                                               |
| `vre_texts`       | `MissingLanguage`, `EmptyText`                                                                                                                                                                                                                           |
| `vre_project`     | `InvalidShortcode`, `DataLicenseNotEnabled`                                                                                                                                                                                                              |
| `vre_permissions` | `UserMismatch`, `InvalidRestrictedView`                                                                                                                                                                                                                  |
| `vre_data_model`  | `CircularInheritance`, `DuplicateCardinality`, `FileVisibilityOnPrivateClass`, `FileVisibilityInPrivateProject`, `LimitedViewNotAllowed`, `IsPartOfWithSeveralTargets`, `PartOfPropertyInCardinalities`, `PartOfTargetNotPlain`, `LinkTargetWithoutFile` |

`InvalidFormat` and `EmptyValue` occur in all domains: they stay in `vre_results`.

The docstring of each operation names its categories, written by hand (R6).

## Examples

### One Handler: Today Compared With the Proposal

Today, a handler of `add_data_model` that reacts to the problems must know each kind:

```python
def handle(result: vre_results.Result) -> None:
    match result:
        case vre_results.Failure(problems=problems) | vre_results.PartialSuccess(failed=problems):
            for problem in problems:
                match problem.detail:
                    case vre_results.InvalidFormat() | vre_results.EmptyValue() | vre_results.MissingLanguage():
                        fix_input(problem)
                    case vre_results.CircularInheritance() | vre_results.DuplicateCardinality():
                        fix_input(problem)
                    # ... one case for each other kind
                    case vre_results.ServerUnreachable() | vre_results.RejectedByServer():
                        retry_later(problem)
                    case vre_results.NotFound():
                        create_project_first()
```

With the proposal, the same handler checks one field for each category:

```python
def handle(result: vre_results.Result) -> None:
    if result.problems.input:
        fix_input(result.problems.input)
    if result.problems.not_found:
        create_project_first()
    if result.problems.server:
        retry_later(result.problems.server)
```

### dsp-tools: `create`

Today `create` calls the project client directly. With dsp-vre, `create` asks the user if the project exists,
and stops on all other problems:

```python
result = vre_project.create_project(session, project=project, on_progress=on_progress)
if result.problems.conflict:
    _exit_if_create_should_not_continue(project.shortcode, exit_if_exists)
elif result.problems:
    raise UnableToCreateProjectError(f"Unable to create project:\n{result.to_string()}")
```

For `create_project`, the only conflict is `AlreadyExists`.

### Set-Up Workflow: One Handler for All Operations

A script that runs several operations uses one function for all results.
The script decides the severity: on a test server, items that fail on the server do not stop it (R10).
An operation that wrote nothing always stops it (R11):

```python
def check(result: vre_results.Result, *, on_prod: bool) -> None:
    if not result.problems:
        print(f"Created {len(result.created)}, skipped {len(result.skipped)}.")
    elif on_prod or result.wrote_nothing:
        sys.exit(result.to_string())
    else:
        print(f"Some items failed:\n{result.to_string()}")
```

## Docs Mock-Up

The docs show which kinds belong to which category on three levels.
The code generates the first two, thus they cannot drift.

### Problems Page

The page has a short introduction and a table of the categories and their kinds.
A script reads the subclasses of each category (`InputProblem.__subclasses__()`) and writes the table.
A test checks that the page is up to date, the same as `scripts/vre_problem_table.py` on the branch
`vre/problem-unions`.

> **Problems**
>
> A `Result` holds `ProblemDetails`. `detail` says what is wrong, `context` says where.
> Each kind belongs to one category. The category says what you can do.
> `problems` has one field for each category. React to a field, or loop over `problems` to show them all.
> `wrote_nothing` says if the operation wrote nothing. `to_string()` gives a message for a person.
> `skipped` lists the items that exist on the server. dsp-vre does not compare them with the input.
> Their values on the server may differ, for example a class that exists gets no cardinalities.
>
> <!-- Generated by `just vre-problem-categories`. Do not edit. -->
>
> | Category          | What you can do                       | Kinds                                                    |
> | ----------------- | ------------------------------------- | -------------------------------------------------------- |
> | `InputProblem`    | Correct the input and run again.      | `CircularInheritance`, `DuplicateName`, `EmptyText`, ... |
> | `ConflictProblem` | Keep the item on the server, or stop. | `AlreadyExists`, `UserMismatch`                          |
> | ...               | ...                                   | ...                                                      |
>
> **Reference** (`:::` directives: the categories, then the shared kinds)

Each kind in the table links to its reference.

### Reference of One Kind

The mkdocstrings option `show_bases: true` shows the category of each kind.
The kinds of a domain are on the page of that domain, under `## Problems`, with one heading for each category.

> **InvalidShortcode**
>
> Bases: `InputProblem`
>
> A shortcode is not valid.

### Reference of One Operation

> **add_group**
>
> Create one or more custom groups in the project. The project must exist.
> A group exists if a group of the project has its name.
>
> | Parameters | ... |
>
> Problem categories: `InputProblem`, `ServerProblem`, `NotFoundProblem`.

The categories of an operation are written by hand in its docstring. This is the only level that can drift.

## Changes

| Stays                                           | Changes                                                                | New                                   |
| ----------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------- |
| `ProblemDetails`, 26 kinds and their fields     | `Result` is one class. `Success`, `PartialSuccess`, `Failure` go away. | The 4 category base classes           |
| `validate()` of each item                       | `to_string()` prints one section for each category and for `skipped`   | `ProblemGroups`, `wrote_nothing`      |
|                                                 | The docstring of `SkippedItem` says that it is not compared            | The kinds in the domain modules       |
|                                                 | `UnsupportedByServer` is deleted                                       | The generated table of the categories |

## Pros and Cons

Pros:

- A caller needs about 3 to 4 checks (R1). It can react to more than one category of one result.
- One structure serves to show and to react (R9). dsp-tools knows the pattern from `validate-data`.
- The docs explain one result class and 4 categories, not 3 classes and 27 kinds (R8).
- The generated table shows the kinds of each category. The categories are not a black box.
- dsp-vre does not decide the severity. Each caller decides it for its context (R10).
- A new kind is a new subclass. No signature and no caller changes (R4).
- A user of the project operations does not see the data-model kinds (R7).

Cons:

- `Result` changes from 3 classes to 1. Callers must change (dsp-vre is at 0.4).
- mypy does not force a caller to check `problems`. With 3 classes, mypy blocks `created` on a `Failure`.
- A specific kind needs a search in its field, not one call (R2).
- mypy does not check that a caller handles all kinds of an operation.
- The categories of an operation are written by hand in its docstring. A review must keep them correct.
- Each new kind needs a decision about its category.
- The kinds are in several modules. A generic handler imports the categories from `vre_results` only.

## Open Questions

1. `BadCredentials` and `MissingRight`: in `ServerProblem`, or in a sixth category `AccessProblem`?
