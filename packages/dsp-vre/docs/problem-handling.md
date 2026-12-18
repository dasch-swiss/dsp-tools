---
status: proposed
date: 2026-12-18
---

# Problem Handling in `dsp-vre`

## Summary

PR #2570 gives each operation its own union of problem kinds, for example `Result[CreateProjectProblem]`.
A caller then needs many `case` statements, and the unions grow with each operation.
This document proposes five problem categories, two helpers on the result, and problem kinds sorted by domain.
The decision: replace the unions of #2570 with this proposal, or keep them.

## Pain Points

1. A caller needs more than 10 `case` statements to handle the problems of one operation.
2. The union types do not help to analyse a result. They list kinds, but the caller decides on a reaction.
3. Generic kinds (server, connection) and domain kinds (data model) are in one flat list of 27 kinds.
4. Each new operation or kind adds or changes unions. The problem grows with the code.
5. A caller must sometimes react, not only show the problems. For example, `create` in dsp-tools asks the
   user what to do if the project exists.

## Requirements

| ID | Requirement                                                                           |
| -- | ------------------------------------------------------------------------------------- |
| R1 | A caller decides the reaction with a maximum of about 5 cases.                        |
| R2 | A caller can find one specific kind, for example `AlreadyExists`.                     |
| R3 | The kinds keep their typed fields for messages (`to_string()`, `to_dict()`).          |
| R4 | A new kind does not change a signature and does not break a caller.                   |
| R5 | No exception for errors of the server (ADR 0001).                                     |
| R6 | The docs say which categories each operation can return.                              |
| R7 | A user of one domain does not see the kinds of other domains.                         |
| R8 | The docs stay short. A static check that a caller handles all kinds is not necessary. |

## Prior Art

| Library                    | Approach                                                     | Used here |
| -------------------------- | ------------------------------------------------------------ | --------- |
| Stripe (Python)            | A few error classes under `StripeError`, with a `code` field | B         |
| boto3                      | Each modeled error is a subclass of `ClientError`            | B         |
| gRPC, Google AIP-193       | About 16 fixed codes, plus a `reason` and `metadata`         | B         |
| pydantic                   | One list of errors, each with `type`, `loc`, `msg`, `ctx`    | E         |
| Swift SE-0413 typed throws | Typed errors only inside one module. Untyped is the default. | Not A     |
| sled (Rust)                | Fatal errors apart from local errors                         | No (R5)   |

## Proposal

### B: Five Categories

Each problem kind is a subclass of one category. The category says what the caller can do.

| Category              | Reaction of the caller                        | Kinds                                                                                                |
| --------------------- | --------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `InputProblem`        | Correct the input and run again.              | 18 kinds, for example `InvalidFormat`, `DuplicateName`, `CircularInheritance`, `UnresolvedReference` |
| `ConflictProblem`     | Decide: keep the item on the server, or stop. | `AlreadyExists`, `UserMismatch`                                                                      |
| `NotFoundProblem`     | Create the missing item first.                | `NotFound`                                                                                           |
| `ServerProblem`       | Try again later, or check the access.         | `ServerUnreachable`, `RejectedByServer`, `BadCredentials`, `MissingRight`                            |
| `NotSupportedProblem` | Do the step in another way.                   | `NotSupportedYet`, `UnsupportedByServer`                                                             |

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

### E: Two Helpers on the Result

`PartialSuccess` and `Failure` get two methods. They take a category or a kind.
The sketch shows `Failure`. `PartialSuccess` reads its problems from `failed`.

```python
def problems_of(self, kind: type[ProblemType]) -> tuple[ProblemDetails, ...]:
    """The problems of this category or kind."""
    return tuple(problem for problem in self.problems if isinstance(problem.detail, kind))


def has(self, kind: type[ProblemType]) -> bool:
    """`True` if a problem is of this category or kind."""
    return bool(self.problems_of(kind))
```

`to_string()` and `to_dict()` of PR #2560 show all problems for a person or a log.

### F: Kinds Sorted by Domain

The categories and the shared kinds stay in `vre_results`. Each domain module exports its own kinds.

| Module            | Kinds                                                                                                                                                                                                                                                    |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `vre_results`     | The 5 categories, `AlreadyExists`, `NotFound`, `DuplicateName`, `UnresolvedReference`, `NotSupportedYet`, `UnsupportedByServer`, the server kinds                                                                                                        |
| `vre_texts`       | `MissingLanguage`, `EmptyText`                                                                                                                                                                                                                           |
| `vre_project`     | `InvalidShortcode`, `DataLicenseNotEnabled`                                                                                                                                                                                                              |
| `vre_permissions` | `UserMismatch`, `InvalidRestrictedView`                                                                                                                                                                                                                  |
| `vre_data_model`  | `CircularInheritance`, `DuplicateCardinality`, `FileVisibilityOnPrivateClass`, `FileVisibilityInPrivateProject`, `LimitedViewNotAllowed`, `IsPartOfWithSeveralTargets`, `PartOfPropertyInCardinalities`, `PartOfTargetNotPlain`, `LinkTargetWithoutFile` |

`InvalidFormat` and `EmptyValue` occur in all domains: they stay in `vre_results`.

### Type Annotations

`Result`, `PartialSuccess` and `Failure` have no type parameter. Each operation returns `Result`.
The docstring of each operation names its categories (R6).

## Examples

### One Handler: #2570 Compared With the Proposal

With #2570, a handler of `add_data_model` that reacts to each kind needs one case for each of 17 kinds:

```python
def handle(result: vre_results.Result[vre_results.AddDataModelProblem]) -> None:
    match result:
        case vre_results.Failure(problems=problems):
            for problem in problems:
                match problem.detail:
                    case vre_results.InvalidFormat() | vre_results.EmptyValue() | vre_results.MissingLanguage():
                        fix_input(problem)
                    case vre_results.CircularInheritance() | vre_results.DuplicateCardinality():
                        fix_input(problem)
                    # ... 11 more input kinds
                    case vre_results.ServerUnreachable() | vre_results.RejectedByServer():
                        retry_later(problem)
                    case vre_results.NotFound():
                        create_project_first()
```

With the proposal, the same handler needs three cases:

```python
def handle(result: vre_results.Result) -> None:
    match result:
        case vre_results.Failure() as failure if failure.has(vre_results.InputProblem):
            fix_input(failure.problems_of(vre_results.InputProblem))
        case vre_results.Failure() as failure if failure.has(vre_results.NotFoundProblem):
            create_project_first()
        case vre_results.Failure() | vre_results.PartialSuccess():
            retry_later(result)
```

### dsp-tools: `create`

`create` stops on an input problem, asks the user if the project exists, and shows the other problems:

```python
match vre_project.create_project(session, project=project, on_progress=on_progress):
    case vre_results.Success():
        return
    case vre_results.Failure() as failure if failure.has(vre_results.AlreadyExists):
        _exit_if_create_should_not_continue(project.shortcode, exit_if_exists)
    case vre_results.Failure() as failure:
        raise UnableToCreateProjectError(f"Unable to create project:\n{failure.to_string()}")
```

Today the same check is `any(isinstance(x.detail, vre_results.AlreadyExists) for x in creation_result.problems)`.

### Set-Up Workflow: One Handler for All Operations

A script that runs several operations uses one function for all results. No operation needs its own type:

```python
def check(result: vre_results.Result) -> None:
    match result:
        case vre_results.Success(created=created, skipped=skipped):
            print(f"Created {len(created)}, skipped {len(skipped)}.")
        case vre_results.Failure() | vre_results.PartialSuccess() as failed if failed.has(vre_results.ServerProblem):
            sys.exit(f"Try again later:\n{failed.to_string()}")
        case vre_results.Failure() | vre_results.PartialSuccess() as failed:
            sys.exit(failed.to_string())
```

## Docs Mock-Up

### Problems Page

The page has a short introduction and the category table. The reference renders the kinds.

> **Problems**
>
> A `Failure` or a `PartialSuccess` holds `ProblemDetails`. `detail` says what is wrong, `context` says where.
> Each kind belongs to one category. The category says what you can do.
> Use `has()` and `problems_of()` to find the problems of one category or one kind.
> `to_string()` gives a message for a person.
>
> | Category | What you can do |
> | -------- | --------------- |
> | ...      | ...             |
>
> **Reference** (`:::` directives: the categories, then the shared kinds)

The kinds of a domain are on the page of that domain, under `## Problems`.

### Reference of One Operation

> **add_group**
>
> Create one or more custom groups in the project. The project must exist.
> A group exists if a group of the project has its name.
>
> | Parameters | ... |
>
> Problem categories: `InputProblem`, `ServerProblem`, `NotFoundProblem`.

## Changes Compared to #2570

| Stays                                           | Goes                                                                | New                             |
| ----------------------------------------------- | ------------------------------------------------------------------- | ------------------------------- |
| `ProblemDetails`, the 27 kinds and their fields | The 26 union aliases                                                | The 5 category base classes     |
| `validate()` of each item                       | The type parameter of `Result`, `Failure`, `PartialSuccess`         | `has()` and `problems_of()`     |
| The validation for each operation (#2570)       | The page "Problems per operation" and the griffe extension of #2571 | The kinds in the domain modules |

## Pros and Cons

Pros:

- A caller needs about 3 to 5 cases (R1). A specific kind is one `has()` call (R2).
- A new kind is a new subclass. No signature and no caller changes (R4).
- A user of the project operations does not see the data-model kinds (R7).
- The docs explain 5 categories, not 27 kinds for each operation (R8).

Cons:

- mypy does not check that a caller handles all kinds of an operation.
- The categories of an operation are in its docstring. A test or a declaration must keep them correct.
- Each new kind needs a decision about its category.
- The kinds are in several modules. A generic handler imports the categories from `vre_results` only.

## Open Questions

1. `BadCredentials` and `MissingRight`: in `ServerProblem`, or in a sixth category `AccessProblem`?
2. `DuplicateName` against an item on the server: `InputProblem` or `ConflictProblem`?
3. R6: write the categories in the docstring by hand, or declare them in the code so that the docs read them?
4. PRs #2570, #2571 and #2572: close them, or keep the validation for each operation of #2570?
