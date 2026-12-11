# Set Up a Project

Each operation of the set-up writes one kind of item. The user guide gives their order.
Most operations share `write_to_project` (`_create/operation.py`).

```mermaid
---
title: One operation on a project that exists
---
stateDiagram-v2
    state "add_group<br/>add_controlled_vocabulary<br/>add_data_model" as entry
    state "ProjectInput" as input
    state "read_project_on_server" as read
    state "input_problems" as validate
    state "Failure" as failure
    state "empty Success" as dry
    state "write: one StepResult for each step" as write
    state "to_result" as toresult
    state "Success or PartialSuccess" as result
    [*] --> entry
    entry --> input: public dataclasses
    input --> read
    read --> failure: error of the server, or no project
    read --> validate: ProjectOnServer
    validate --> failure: problems
    validate --> dry: dry_run
    validate --> write: no problems, WriteContext
    write --> toresult: complete steps, and the error of the server
    toresult --> result
```

- `ProjectInput` (`models/complete_input.py`) holds the items of one operation. The other kinds stay empty.
- `ProjectOnServer` (`_create/models/server_project_info.py`) holds the project IRI, the `ExistingItems` and the
  members of the project.
  The validation uses it to resolve references, and the writes use it to skip the items that exist.
- `input_problems` (`_create/validation.py`) joins `validate()` of each item, `check_complete_input` and
  `unsupported_problems`.
- `WriteContext` (`_create/writes.py`) holds what each step needs: the session, the project IRI, the input,
  the existing items, `ProjectIris` and the receiver of the progress events.

## The Steps of Each Operation

| Operation                   | Steps in `_create/writes.py` or its own code                                   |
| --------------------------- | ------------------------------------------------------------------------------ |
| `create_project`            | `new_project`                                                                  |
| `set_legal_settings`        | Its own code in `project/legal.py`                                             |
| `set_permission_settings`   | `replace_group_doaps` (`_create/server/default_permissions.py`)                |
| `add_controlled_vocabulary` | `controlled_vocabularies`                                                      |
| `add_group`                 | `groups`                                                                       |
| `add_user`                  | `write_users` (`_create/users.py`)                                             |
| `add_membership`            | `read_membership_targets`, `write_memberships` (`_create/users.py`)            |
| `add_data_model`            | `data_model_items`: data models, classes, properties, cardinalities, overrules |

The domain pages show the conversions of each step:
[Project](../project.md), [Permissions](../permissions.md), [Data model](../data-model.md) and
[Controlled vocabularies](../controlled-vocabularies.md).
An error of the server stops the operation. See [Problems](../working-with-dsp-vre/problems.md).
