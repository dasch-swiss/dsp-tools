# ADR for the Python Package `dsp-vre`

## Summary

`dsp-vre` is a Python client library for the DSP-API of a DSP server.
DaSCH tools, DaSCH services and external researchers use it for all their access to the DSP-API.
This ADR records the public interface of `dsp-vre`: its principles, the package name, the import paths, the names of
the operations, the result model and the domains.
The internals are out of scope, except for the split between public operations and internal primitives.

## Context

`dsp-tools` reaches the DSP-API with HTTP clients (`dsp_vre.clients`).
Other DaSCH services and researchers need the same server access, but the clients expose API concepts (routes, JSON-LD,
the separate ingest service) to the caller.

The package has two user groups:

- DaSCH tools and services, which use the package for all their access to the DSP-API.
- External researchers, who use the package in scripts and notebooks.

## Decision

### Scope of the Split

The split is complete when `dsp-vre` supports all features of `dsp-tools`, except for those in the "Not Supported" table
of each interface document. Each row of the table gives the reason.
Each domain lists later capabilities under "Future work", for example the export of data.

If an operation exists but one of its options is missing, the input accepts the option, and the operation returns
`InvalidInput` with a `NotSupportedYet` problem. If a whole operation is missing, there is no stub for it: the docs list
it under "Not Supported Yet". This way, the code shows only what works, and the docs show the current state.

### Principles

1. **Intent over procedure.**
   The user states the result, for example "create this data".
   The package decides on the order, the batching and the retries.
   The user doesn't have to know that resources with circular links need two steps.
2. **No API concepts.**
   Routes, JSON-LD, API versions and the separate ingest service are not visible.
   The user sees one DSP server.
3. **Python objects in and out.**
   Input and output are typed, immutable dataclasses.
   File formats (JSON, XML, Excel) are not part of the package.
   A read returns separate read models, not the input dataclasses, because the server can hold data that an input
   dataclass doesn't accept, for example a user without a password or a GUI element that the package doesn't support.
   Converting a read model to an input model reports the information that gets lost.
   The name of the read operation is not decided.
4. **Local references.**
   The user refers to items by their own ID, name or shortcode.
   The package returns the server IRIs as part of the result.
5. **A sequence of items.**
   An operation that writes takes one sequence for each kind of item, even if there is only one item.
   The exceptions are operations that write to a single project: an operation that creates a project takes the project
   with its legal settings, and a `set` operation takes the settings of the project.
6. **A report, not an exception for each item.**
   An operation with several writes returns a report with one entry per write.
   This way, the caller sees which part of an item failed, for example the visibility of a class.
   Creating resources returns a batch: one result per resource, with the links between the resources.
7. **Each domain covers create, read, update and delete.**
   The names of the operations state the intent, for example `create_or_skip_data_model`.
    - The caller chooses what happens if an item already exists. Each behaviour is a function of its own, never a
      parameter. The variants are strict, skip and verified (see [Names of the Operations](#names-of-the-operations)).
    - One operation can write several kinds of items, for example a data model with its classes and properties.
      It calls internal primitives, and each primitive writes one item with one write.
    - Update changes an existing item or adds to it.
    - All items can be deleted. On Data, delete marks an item as deleted and doesn't erase it.
8. **A second call completes an interrupted operation.**
   The caller calls the skip or the verified variant with the same input, and this call writes the items and the parts
   of items that are still missing. For a `set` operation, the caller calls the same operation again.
   There are two exceptions:
    - If a new project lacks some of its legal settings, `set_legal_settings` writes them. A second call of the
      operation that creates the project doesn't.
    - Creating resources needs a resume state. A resource has no name by which the server could find it again, so a
      second call would create duplicates. If the creation of resources is interrupted, it therefore returns a resume
      state, which the user passes to the next call to continue.
9. **Permissions through a user-friendly abstraction layer.**
   The interface gives easy-to-understand options for the permissions:
   the project roles read, write and admin, and a visibility on the items of the data model.
   The goal is that the options cover all permission needs without too much complexity.
   A user can also be a member of custom groups, as in `dsp-tools` today.
   A visibility doesn't refer to a group.
   The full DSP permission model (permission levels on groups) is future work.
10. **Rights are known before an operation.**
    The operation `allowed_operations` returns the operations that the current user can do, as members of an enum.
    A client can therefore check the rights before it starts an operation.
11. **Functional error model.**
    Runtime conditions are results, for example invalid input, a rejection by the server or an unreachable server.
    Each operation has its own success type and its own short list of problems, so the signature shows what can go
    wrong, and mypy checks callers that want to handle every case. An operation doesn't raise an exception for a runtime
    condition. A caller that wants one calls `expect()`. Programming errors do raise. For example, if a field has the
    wrong type, the factory raises a `TypeError`.

### Package Name

The PyPI name is `dsp-vre`. The import name is `dsp_vre`.
The repository that holds the package at the end has the name `dsp-vre`.
Thus the package needs a different name.

### Import Paths

`dsp-vre` and `dsp-tools` use the same names, for example `create_project`.
If a caller imports only the function, the reader can't see which package it comes from.
If a caller imports from a file path, the import breaks when a file of `dsp-vre` moves.

1. **One public module for each group of names.**
   The public modules are subpackages of `dsp_vre` with the prefix `vre_`:

   | Module                        | Content                                                                                                     |
   | ----------------------------- | ----------------------------------------------------------------------------------------------------------- |
   | `vre_session`                 | `connect` and `Session`. The domain Connection.                                                             |
   | `vre_project`                 | The domain Projects.                                                                                        |
   | `vre_permissions`             | The domain Permissions.                                                                                     |
   | `vre_data_model`              | The domain Data model, with the names of classes and properties and the refs.                               |
   | `vre_controlled_vocabularies` | The domain Controlled Vocabularies.                                                                         |
   | `vre_data`                    | The domain Data.                                                                                            |
   | `vre_results`                 | All that an operation returns or raises: results, reports, problems, exceptions, contexts, progress events. |
   | `vre_texts`                   | `Language`, `Label`, `Comment`, `Description` and their factories.                                          |

2. **The caller imports the module, not the name.**

   ```python
   from dsp_vre import vre_project

   result = vre_project.create_project(session, project)
   ```

   The prefix shows the package at each call, and the caller doesn't need an alias.
   A plain module name such as `project` would collide with local variables of the caller.
3. **The `__init__.py` of each public module lists its names in `__all__`.**
   It re-exports the names from the internal modules.
   Each name is public in one module only.
4. **All other modules are internal.** Their names start with an underscore, for example `_core` and
   `_complete_input`. A file in an internal module can move without changing the public interface.
5. **`dsp-tools` uses the public modules and `dsp_vre.clients` only.**
   A ruff `banned-api` rule (TID251) in `dsp-tools` bans imports from `dsp_vre._*`.
   The `clients` stay importable until `dsp-tools` uses the domain operations instead.
   Then they become internal.

#### Alternatives of the Import Paths

- **Import the functions.** The call wouldn't show the package, and two packages with the same names would collide.
- **One flat module `dsp_vre`.** All names would have to be unique across all domains.
- **Plain domain names, for example `dsp_vre.project`.** The caller would have to define an alias,
  or the module name would collide with local variables.
- **The prefix `dsp_`.** "DSP" is the name of the platform, and `dsp-tools` uses it too.
  The prefix would therefore not identify `dsp-vre`.

### Synchronous Interface Only

The package has a synchronous interface only, for these reasons:

- Researchers use scripts and notebooks.
  Notebooks run their own event loop, which makes an asynchronous interface difficult to use there.
- Speed comes from parallel work inside the package (principle 1), not from the interface.
- An asynchronous interface can come later as a separate module, if a user needs it.

### Names of the Operations

The name of an operation that writes consists of the verb, then the variant, then the object, for example
`create_or_skip_users`. The verb says what the operation does:

| Verb     | Meaning                                                       | Can the item exist? | Examples                                                                 |
| -------- | ------------------------------------------------------------- | ------------------- | ------------------------------------------------------------------------ |
| `create` | Makes a new item that has its own name or IRI.                | Yes                 | Project, user, group, data model, class, property, controlled vocabulary |
| `add`    | Attaches something without an identity of its own to an item. | Yes                 | Membership                                                               |
| `set`    | Replaces a value that is always there.                        | No                  | Legal settings, permission settings                                      |

The variant says what happens if the item already exists:

| Variant  | Example                  | If the item already exists                                                                              |
| -------- | ------------------------ | ------------------------------------------------------------------------------------------------------- |
| Strict   | `create_users`           | It is a problem: `AlreadyExists`.                                                                       |
| Skip     | `create_or_skip_users`   | It is a success: `Existing`. This doesn't claim that the item matches the input.                        |
| Verified | `create_or_ensure_users` | It is a success, `Existing`, if it matches the input. If not, you get a problem that says what differs. |

- The name of the strict variant has no variant part. A `set` operation has no variants.
- The package has a variant only if a use case needs it.
  The name always shows the behaviour, even if an operation has only one variant.
- Skipping applies to each write, not to the whole item. An existing item still gets its missing children, for example
  an existing class gets its missing cardinalities.
- `create_project` and `create_or_skip_project` write the legal settings only for a project that the call created, so a
  mistyped shortcode can't change somebody else's project. `set_legal_settings` changes an existing project.
- A skip variant still verifies one part of an item where a silent difference would be dangerous.
  For example, `create_or_skip_data_model` verifies the visibility of a class.
- The docstring of the operation says what it compares.

An operation that only checks the input is called `validate_<object>`, for example `validate_data_model`.
It only reads from the server, so it has no variants, and every user can call it.

- It does all the checks that the writing operation does before its first write, with the same code.
  The same input therefore leads to the same `InvalidInput` or `NotFound`.
- Its success value is a preview: which writes are missing, which items exist, and which problems the reads revealed.
  It is not a report, because a report says what an operation wrote.
- If the preview contains problems, `expect()` raises the exception of the first one. Otherwise, it returns the preview.
  A caller that wants to see the problems reads them from the `Success`.
- It doesn't promise that the server will accept every write.
- It is a function of its own, and not a parameter such as `dry_run`, because a parameter never changes the behaviour of
  an operation (principle 7).
- Only the data model has one. Other objects get one if a use case needs it.

The verbs for update and delete are not decided.

### Result Model

Each operation returns `Result[A, B]` (principles 6, 8 and 11).
`A` is the success type of the operation, and `B` lists the reasons why the operation may have no success.
For example:

```python
type Result[A, B] = Success[A] | Failure[B]

type UserProblem = MissingRight | Rejected


def create_users(
    session: Session, users: Sequence[User]
) -> Result[
    Report[Created, AlreadyExists | UserProblem], InvalidInput | Stopped[Created, AlreadyExists | UserProblem]
]: ...
```

- The success of an operation that writes is a report. The problems of the single writes are inside the report, so a
  `Success` means that the operation ran to the end, not that every write worked.
- The operation as a whole can fail with `InvalidInput`, `NotFound` or `Stopped`. An operation can leave some of these
  out or add others. After `InvalidInput` and `NotFound`, nothing was written. After `Stopped`, some items can be on the
  server.
- Any report can contain `NotAttempted`, and the report inside `Stopped` can also contain `OutcomeUnknown`.
  The signatures therefore don't repeat these two problems.

The diagram shows the possible outcomes of an operation that writes.

```mermaid
---
title: Outcomes of One Operation
---
stateDiagram-v2
    state "Success with a report" as success
    state "Failure with InvalidInput or NotFound" as refused
    state "Failure with Stopped" as stopped

    [*] --> Running
    Running --> success: no defect
    Running --> refused: a problem before the first write
    Running --> stopped: a defect
    stopped --> Running: second call, see principle 8
    success --> [*]
    refused --> [*]
    stopped --> [*]

    note right of success
        The report can contain failed writes.
    end note
    note right of stopped
        The report shows which writes ran
        and which one the defect interrupted.
    end note
```

#### Problems and Defects

A **problem** is an answer: the operation did its job and found out that, for example, the project doesn't exist.
A **defect** means that there is no answer, for example because the connection was lost.

- Each kind of problem is one final class, for example `NotFound`, `MissingRight` or `Rejected`.
- If an existing item differs from the input, the problem has a specific kind whose name ends in `Mismatch`, for example
  `UserMismatch` or `VisibilityMismatch`. There is no general kind for this, because each one has its own cause and its
  own solution.
- All input errors together are one problem. `InvalidInput` holds the complete list. Callers normally print the list and
  don't react to a single entry, so an individual input error has no exception of its own.
- An operation returns a defect as `Failure(Stopped(...))`. This includes `connect`.
  `Stopped` holds the report with its exact types, and its field `cause` is the defect.
- If the creation of resources is interrupted, it returns `Failure(StoppedBatch(...))` with the outcomes and the resume
  state. The caller has to take the state from the result before calling `expect()`, which raises only the defect.
- An exception never contains a report, because exception classes can't be generic in Python.

#### The Report

A step is one write of an operation. The report has one entry per step, in the order of the writes.
Each entry says what the step wrote, which input item the step belongs to, and what the outcome was.

- An operation checks the input completely and plans all its steps before the first write.
  This is also true for `create_project`, where one plan contains the project and its legal settings.
  The exception is `create_or_skip_project`, whose plan depends on its first write. If the project exists, the plan
  contains no legal settings.
- A failed step only blocks the steps that depend on it. All others are still tried.
  A blocked step gets the problem `NotAttempted`, which names the step that blocked it.
  There is no parameter to change this. A different behaviour would be a separate function.
- A defect ends the run. The interrupted step is `OutcomeUnknown`, and all later steps are `NotAttempted`.
  If the defect came before the steps were planned, the report is empty and nothing was written.

#### Exceptions

In the public interface, only `expect()` and `expect_report()` raise an exception for a runtime condition.

- `expect()` means "I expect that everything worked". It returns the value, for example the session or the report.
  It raises if the operation failed as a whole, and also if a single write in the report failed.
- `expect_report()` returns the report even if some writes failed, and raises only if the operation failed as a whole.
  It exists only for operations that return a report. On any other result, it is a type error.

`expect()` is the strict method and has the short name, because a `Success` can contain failed writes. If `expect()` let
those through, a script could carry on after a failure without anyone noticing.

There are two families of exceptions, which never mix:

- `ExpectationFailedError`: there was a problem.
  Each kind of problem has one subclass, for example `NotFoundError`. The exception carries the problem.
- `DefectError`: there was a defect. For `Stopped`, both methods raise the original defect.

The direct subclasses of `DefectError` are categories, which tell the caller what to do next.
The subclasses of a category say what happened. Adding one doesn't affect callers that catch the category.

| Category              | What happened                                       | What the caller can do                |
| --------------------- | --------------------------------------------------- | ------------------------------------- |
| `ConnectionLostError` | The server didn't answer.                           | Check the connection and call again.  |
| `NotLoggedInError`    | The server doesn't accept the session.              | Log in again and use the new session. |
| `ServerError`         | The server reported an error of its own.            | Try again, it may work.               |
| `InternalError`       | The package doesn't understand the server's answer. | Report it. Trying again won't help.   |

`InternalError` is never raised itself, only its three subclasses:

- `UnexpectedStatusError`: the package doesn't expect the status code for this request.
- `MalformedAnswerError`: the package can't read the answer.
- `UnsupportedDataError`: the server has data that the package doesn't know.

The caller can solve some defects, for example `NotLoggedInError`, but not others.
`DefectError` is therefore a subclass of `DspVreBaseError`, and not of `DspVreUserError` or `DspVreInternalError`.

#### Operations and Primitives

When a public operation writes, it never talks to the server directly. It calls internal functions, the primitives.

- A primitive takes one item, does one write and returns one result.
  The item contains exactly what the primitive writes. If the public object contains more, the primitive takes a
  narrower private class instead.
- A primitive tries the write first and reads only if the server refuses. It then reads as much as it needs to name the
  precise problem. For example, a refusal because of a missing right becomes `AlreadyExists` if the item exists.
  The exception is a route that accepts only IRIs, where the primitive has to look up the IRIs first.
- A primitive is always strict. The variants of an operation differ in how they treat its answer.
- A primitive raises a defect, because a single write has nothing to report. The operation catches it and returns
  `Stopped`.
- No public module exports a primitive. Only the modules of the operations import them.

#### Alternatives of the Result Model

- **One result type for all operations**, with one list of all problem kinds.
  The signature wouldn't say which problems the operation can return, and the list would grow with every new operation.
- **A few problem categories, the same for all operations.**
  A new kind wouldn't change anything for callers. But every operation would have the same signature,
  and mypy couldn't tell a caller that it doesn't handle a kind.
- **A parameter for items that exist, or for the behaviour after a failure.**
  The signature would have to cover the outcomes of all behaviours, and each caller would handle cases that can't occur.
- **Exceptions for all failures.** The signature doesn't show them, and a type checker doesn't check them.
- **A defect as an exception that carries the report.** The report would lose its exact types.
  If the caller didn't catch the exception, the report and the resume state would be lost.

### Domains

The package has six domains.
The diagram shows which domains depend on which others. An arrow points to the domain that is needed.
All domains need Connection, through Projects.

```mermaid
---
title: Domains of dsp-vre
---
flowchart LR
    connection["Connection<br/>credentials"]
    projects["Projects<br/>metadata, legal info,<br/>migration"]
    permissions["Permissions<br/>users, project roles,<br/>groups, rights"]
    datamodel["Data model<br/>ontologies, classes,<br/>properties, mappings"]
    controlled_vocabularies["Controlled Vocabularies<br/>lists, nodes"]
    data["Data<br/>create, validate"]

    projects --> connection
    permissions --> projects
    datamodel --> projects
    controlled_vocabularies --> projects
    data --> datamodel
    data --> controlled_vocabularies
    data -->|legal info| projects
    data -->|project roles| permissions
```

Each domain lists the capabilities in scope for the first release.
"Future work" lists the capabilities for later releases.

#### Connection

- Connect to a server with credentials.

Future work: none at this time.

#### Projects

- Project with metadata.
- Legal info: licenses, copyright holders, default authorship.
- Migration: export a project from one server and import it into another server.
  The export includes the data model and the admin data.

Future work:

- Embargo: data is hidden until an end date, with embargo metadata. Needs support in DSP-API first.
- Private project ("VRE mode"): the project is hidden entirely from non-members, including its data model.
  Needs support in DSP-API; until then, approximated with permissions.
- Access rights: the rights that apply once a project is in the archive. Needs support in DSP-API first.

#### Permissions

- Users, their project roles and their custom groups.
- Operations that the current user can do (principle 10).

#### Data Model

- Ontologies, classes, properties, cardinalities and their visibility.
- External mappings of classes and properties.

#### Controlled Vocabularies

- Lists and nodes.

Future work:

- Reorder nodes.
- Change labels and comments of nodes.

#### Data

- Create data: resources, values and files as one unit.
  The package selects the ingest strategy.
- Validate data against the data model on the server.
  The validation includes files and existing data.
  The validation runs in the package and doesn't change the server.

Future work:

- Add values to existing resources.
- Replace existing values and files.
- Change permissions of resources and values without versioning of the data.
- Export data as Python objects, for example by class.

## Consequences

Positive:

- DaSCH tools, DaSCH services and researchers use one server interface.
- API changes on the server affect `dsp-vre` only, not its callers.
- File formats stay in `dsp-tools`, so `dsp-vre` stays free of JSON, XML and Excel parsing.
- The signature of an operation says what can go wrong. A new operation doesn't affect the problem lists of the others.
- The name of an operation says what happens to an item that already exists.
- After a lost connection, the caller knows what was written.
- Each call shows the package and the group of the name, and the internal files can move without breaking the callers.

Negative:

- `dsp-tools` and `dsp-vre` have two release cycles.
- `dsp-tools` depends on a pinned version range of `dsp-vre`.
- `dsp-vre` states the `dsp-api` versions that it supports.
- A synchronous interface can be too slow for callers that need many parallel operations.
- There are two levels to understand: the result, and the report inside it. A `Success` can contain failed writes.
- A `Failure` doesn't always mean that nothing was written.
- Every kind of problem needs two classes, the problem and its exception.
- The variants add public names, and callers have to choose between them.
- A run in which many users, groups or memberships already exist sends more requests than the first run, because each
  refused write is followed by a read.
- After an interrupted strict operation, the caller needs a different variant to finish the work.
- Defects follow two rules: a primitive raises them, and an operation returns them.
- The prefix repeats the package name in the full path: `dsp_vre.vre_project`.
- Each public `__init__.py` has an `__all__` that must stay in step with the internal modules.

Not yet in code: the domain Data with `vre_data`, `StoppedBatch` and the resume state (not scheduled).

Not yet in code: the operations that read, update and delete items (not scheduled).

Not yet in code: the migration of a project, and the check of the server version (not scheduled).

Not yet in code: `dsp-tools` calls the operations in place of `dsp_vre.clients` (not scheduled).

Enforced by: `test_public_modules.py` (the public names), `test_conventions.py` (the imports of the primitives and of
the modules that send requests, and that a `validate_<object>` reaches only primitives that read),
`test_no_dsp_tools_import.py` and the ruff rule `TID251` in both packages (the direction of the imports), and mypy with
`warn_unreachable` in `dsp-vre` (the problems in a signature).

## Open Decisions

### Progress, Reporting and Continuation

The topics below are different mechanisms that don't compete with each other.
Each topic says what is decided and what is still open.

- **Callback.**
  Each operation that returns a report takes an optional function `on_progress`.
  The package calls it once for each entry of the report, with the entry, the count and the total.
  If the function raises an exception, the run carries on, because otherwise the caller would lose the report.
  The callback for creating resources is not decided.
- **Standard logging.**
  The package writes to a Python logger with the fixed name `dsp_vre`.
  The caller configures handlers, formats and files.
  The levels are not decided. One proposal is `INFO` for start, end and summary of an operation, `DEBUG` for each item,
  and `WARNING` for failed items.
- **Resume state.**
  Only creating resources returns a resume state (principle 8).
  The user passes the state back to the same operation, which doesn't create finished items again.
  The fields of the state are not decided.
  The package provides functions to save the state to a file and to read it from a file.
  If the client process ends during a run, the operation can't return a state.
  Whether the package saves a state during the run is not decided.
- **Server-side state (long term).**
  Without it, the client holds the state while it creates resources.
  If a defect ends the run, the user has to keep the resume state.
  In the long term, the server could run the creation and keep its state, for example with a streaming platform such as
  Kafka. The client would then only send the data and read the progress from the server.
  This needs significant infrastructure work and an asynchronous interface in the package.
  It is out of scope for the first release.
- **The meaning of a 500.**
  DSP-API answers 500 when a lock is taken, where trying again helps, but also for real bugs, so `ServerError` can't
  tell them apart. The Linear issue [DEV-8714](https://linear.app/dasch/issue/DEV-8714) lists this and the other wishes
  for DSP-API.
- **Long-running tasks, updates, deletes and file uploads.**
  The result model has not been tested for them and may need a change.
- **Masking vs. Exposing.**
  In some cases, the package hides a behaviour, for example that `xmlupload` creates one resource after the other.
  In other cases, the package exposes a granular behaviour for the medium term, but not for the long term.

Each open topic about creating resources gets evaluated against one real use case before a decision.

## Related Documents

- [Results](../../user/working-with-dsp-vre/results.md): how a caller handles a result.
- [Architecture](../working-with-dsp-vre/architecture.md): the code of the result model.
- [Map: `dsp-vre` domains in `dsp-tools`](https://github.com/dasch-swiss/dsp-tools/blob/main/docs/dsp-tools-split/dsp-vre-to-tools-map.md):
  which `dsp-tools` command uses which domain, with the `dsp-tools create` worked example.
- [Set-up for the split](https://github.com/dasch-swiss/dsp-tools/blob/main/docs/dsp-tools-split/dsp-tools-split-package-setup.md):
  repository layout, dependency direction and release timeline.
