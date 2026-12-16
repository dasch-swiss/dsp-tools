---
status: proposed
date: 2026-11-11
---

# ADR for the Python Package `dsp-vre`

## Summary

`dsp-vre` is a Python client library for the DSP-API of a DSP server.
DaSCH tools, DaSCH services and external researchers use it for all their access to the DSP-API.
This ADR records the public interface of `dsp-vre`: principles, package name, result model and domains.
The internals are out of scope.

## Context

Today, the server clients live in `src/dsp_tools/clients/`, and only `dsp-tools` uses them.
Other DaSCH services and researchers need the same server access, but they cannot use these clients.
The clients also show API concepts (routes, JSON-LD, the separate ingest service) to the caller.

The package has two user groups:

- DaSCH tools and services, which use the package for all their access to the DSP-API.
- External researchers, who use the package in scripts and notebooks.

## Decision

### Scope of the Split

The split is complete when `dsp-vre` supports all features of `dsp-tools`.
The exceptions are the features in the "Not Supported" table of each interface document.
Each row of the table gives the reason.
Each domain lists later capabilities under "Future work", for example the export of data.
A missing option of an operation that exists is accepted in the input,
and the operation returns a `NotSupportedYet` problem.
A missing operation has no stub: the docs list it under "Not Supported Yet".
Reason: the code shows only what works, and the docs show the current state.

### Principles

1. **Intent over procedure.**
   The user states the result, for example "create this data".
   The package decides the order, the batching and the retries.
   The user does not know that resources with circular links need two steps.
2. **No API concepts.**
   Routes, JSON-LD, API versions and the separate ingest service are not visible.
   The user sees one DSP server.
3. **Python objects in and out.**
   Input and output are typed, immutable dataclasses.
   File formats (JSON, XML, Excel) are not part of the package.
   A read returns separate read models, not the input dataclasses.
   The server can hold data that an input dataclass does not accept,
   for example a user without a password or a GUI element that the package does not support.
   A conversion from a read model to an input model reports the information that gets lost.
   The name of the read operation is not decided.
4. **Local references.**
   The user refers to items by their own ID, name or shortcode.
   The package returns the server IRIs as part of the result.
5. **One item or many.**
   Each operation accepts one item or a collection.
6. **Results, not exceptions per item.**
   A bulk operation returns a result with the created items and the failures.
7. **Each domain covers create, read, update and delete.**
   The names of the operations state the intent, for example `add_data_model`.
    - An operation that creates a container, for example `create_project`, fails if the container exists.
    - An operation that adds items to a container, for example `add_group`, skips the items that exist.
      It does not change them. Its result reports the skipped items.
    - Each operation writes one kind of item. The caller calls the operations in order.
      The package has no aggregate operation, because an aggregate assumes what the caller wants.
    - The caller selects the operation. The package does not decide what happens if an item exists.
    - Update changes or adds to an item that exists.
    - Delete is possible for all items. On Data, delete marks an item as deleted and does not erase it.
8. **Long operations can continue.**
   An interrupted bulk operation returns a state that the user gives back to continue.
9. **Permissions through a user-friendly abstraction layer.**
   The interface gives easy-to-understand options for the permissions:
   the project roles read, write and admin, and a visibility on the items of the data model.
   The goal: the options cover all permission needs, without too much complexity.
   A user can also be a member of custom groups, as in `dsp-tools` today.
   A visibility does not refer to a group.
   The full DSP permission model (permission levels on groups) is future work.
10. **Rights are known before an operation.**
    A helper function returns an enum of the operations that the current user can do.
    As a result, a client can check the rights before it starts an operation.
11. **Functional error model.**
    Runtime conditions are results, for example invalid input, a rejection by the server,
    an unreachable server, a partial success or a feature that the server does not support.
    Programming errors raise, for example a wrong type of a field: the factory raises a `TypeError`.
    The result is a union of dataclasses. Each variant holds only its own data.

### Package Name

The PyPI name is `dsp-vre`. The import name is `dsp_vre`.
The repository that holds the package at the end has the name `dsp-vre`.
Thus the package needs a different name.

### Synchronous Interface Only

The package has a synchronous interface only. The reasons are:

- Researchers use scripts and notebooks.
  Notebooks run their own event loop, thus an asynchronous interface is difficult to use there.
- Speed comes from parallel work inside the package (principle 1), not from the interface.
- An asynchronous interface can come later as a separate module, if a user needs it.

### Result Model

Each operation returns a result object for runtime conditions (principles 6, 8 and 11).
The result is a union of frozen dataclasses, one for each outcome:

```python
type Result = Success | PartialSuccess | Failure | Interrupted

match result:
    case Success():
        ...
    case PartialSuccess():
        ...
    case Failure():
        ...
    case Interrupted():
        ...
    case _:
        assert_never(result)
```

The fields of each variant are not decided.
The diagram shows the outcomes of one operation.

```mermaid
---
title: Outcomes of One Operation
---
stateDiagram-v2
    [*] --> Running
    Running --> Success
    Running --> PartialSuccess
    Running --> Failure
    Running --> Interrupted
    Interrupted --> Running: user gives back the continuation state
    Success --> [*]
    PartialSuccess --> [*]
    Failure --> [*]

    note right of PartialSuccess
        Result holds the created items
        and the failed items.
    end note
    note right of Interrupted
        Result holds the items that are not done
        and the ID-to-IRI map of the done items.
    end note
```

### Domains

The package has six domains.
The diagram shows which domain needs which other domain. An arrow points to the domain that is needed.
All domains need Connection through Projects.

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
  The validation runs in the package and does not change the server.

Future work:

- Add values to existing resources.
- Replace existing values and files.
- Change permissions of resources and values without versioning of the data.
- Export data as Python objects, for example by class.

## Consequences

Positive:

- DaSCH tools, DaSCH services and researchers use one server interface.
- API changes on the server affect `dsp-vre` only, not its callers.
- File formats stay in `dsp-tools`. `dsp-vre` stays free of JSON, XML and Excel parsing.

Negative:

- `dsp-tools` and `dsp-vre` have two release cycles.
- `dsp-tools` depends on a pinned version range of `dsp-vre`.
- `dsp-vre` states the `dsp-api` versions that it supports.
- A synchronous interface can be too slow for callers that need many parallel operations.

## Open Decisions

### Progress, Reporting and Continuation

Status: not decided.

The topics below are different mechanisms. They do not compete with each other.
For each topic, the exact behaviour is not defined.

- **Callback.**
  The user gives an optional function to a long operation, for example `on_progress`.
  The package calls the function after each item with one progress event:
  items done, items total, current item, and failures so far.
- **Standard logging.**
  The package writes to a Python logger with the fixed name `dsp_vre`.
  The caller configures handlers, formats and files.
  Levels: `INFO` for start, end and summary of an operation, `DEBUG` for each item, `WARNING` for failed items.
- **Continuation state.**
  An interrupted bulk operation returns a dataclass with the items that are not done,
  and the ID-to-IRI map of the items that are done.
  The package gives functions to save the state to a file and to read it from a file.
  The user gives the state back to the same operation, which does not create done items again.
- **Server-side state (long term).**
  Today, the client holds the state of a bulk operation.
  If the client stops, the user must keep the continuation state.
  Long term, the server can run the bulk operation and keep its state,
  for example with a streaming platform such as Kafka.
  The client then only sends the data and reads the progress from the server.
  This needs significant infrastructure work and an asynchronous interface in the package.
  It is out of scope for the first release.
- **Masking vs. Exposing.**
  In some cases, the package hides a behaviour, for example the creation of one resource after the other in `xmlupload`.
  In other cases, the package shows a granular behaviour for the medium term, but not for the long term.

Each topic gets evaluated against one real bulk-create use case before a decision.

## Addendum: Import Paths

Date: 2026-12-15. Status: proposed.

### Context of the Addendum

`dsp-vre` and `dsp-tools` use the same names, for example `create_project`.
A caller that imports the function alone cannot see which package it comes from.
Today, the callers import from the file paths, for example `dsp_vre.project.operations`.
Thus, a change to the internal files of `dsp-vre` breaks the callers.

### Decision of the Addendum

1. **One public module for each group of names.**
   The public modules are subpackages of `dsp_vre` with the prefix `vre_`:

   | Module                        | Content                                                                                                       |
   | ----------------------------- | ------------------------------------------------------------------------------------------------------------- |
   | `vre_session`                 | `connect`, `Session` and `Connected`. The domain Connection.                                                  |
   | `vre_project`                 | The domain Projects.                                                                                          |
   | `vre_permissions`             | The domain Permissions.                                                                                       |
   | `vre_data_model`              | The domain Data model, with the names of classes and properties and the refs.                                 |
   | `vre_controlled_vocabularies` | The domain Controlled Vocabularies.                                                                           |
   | `vre_data`                    | The domain Data.                                                                                              |
   | `vre_results`                 | All that an operation returns: result variants, items, progress events, contexts, problems and problem types. |
   | `vre_texts`                   | `Language`, `Label`, `Comment`, `Description` and their factories.                                            |

2. **The caller imports the module, not the name.**

   ```python
   from dsp_vre import vre_project

   result = vre_project.create_project(session, project)
   ```

   The prefix shows the package at each call. The caller needs no alias of its own.
   A plain module name such as `project` collides with local variables of the caller.
3. **The `__init__.py` of each public module lists its names in `__all__`.**
   It re-exports the names from the internal modules.
   Each name is public in one module only.
4. **All other modules are internal.** Their names start with an underscore, for example `_create` and
   `_complete_input`. A file in an internal module can move without a change to the public interface.
5. **`dsp-tools` uses the public modules only.**
   A ruff `banned-api` rule (TID251) in `dsp-tools` bans imports from `dsp_vre._*`
   and from paths below a public module.
   The `clients` stay public until `dsp-tools` uses the domain operations instead.
   Then they become internal.

### Alternatives of the Addendum

- **Import the functions.** The call site does not show the package. Two packages with the same names collide.
- **One flat module `dsp_vre`.** All names must be unique across all domains.
- **Plain domain names, for example `dsp_vre.project`.** The caller must give an alias,
  or the module name collides with local variables.
- **The prefix `dsp_`.** "DSP" is the name of the platform, and `dsp-tools` uses it too.
  Thus, the prefix does not identify `dsp-vre`.

### Consequences of the Addendum

Positive:

- Each call shows the package and the group of the name.
- The internal files of `dsp-vre` can move without a break for the callers.

Negative:

- The prefix repeats the package name in the full path: `dsp_vre.vre_project`.
- Each public `__init__.py` holds an `__all__` that must stay in step with the internal modules.

## Related Documents

- [Map: `dsp-vre` domains in `dsp-tools`](https://github.com/dasch-swiss/dsp-tools/blob/main/docs/dsp-tools-split/dsp-vre-to-tools-map.md):
  which `dsp-tools` command uses which domain, with the `dsp-tools create` worked example.
- [Set-up for the split](https://github.com/dasch-swiss/dsp-tools/blob/main/docs/dsp-tools-split/dsp-tools-split-package-setup.md):
  repository layout, dependency direction and release timeline.
