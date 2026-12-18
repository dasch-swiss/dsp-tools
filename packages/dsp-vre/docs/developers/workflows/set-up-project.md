# Set Up a Project

Each operation of the set-up writes one kind of item. The user guide gives their order.
Each operation has its own code, in the module of its domain. Each one reads only what it needs from the server.

```mermaid
---
title: One operation on a project that exists
---
stateDiagram-v2
    state "project_iri" as iri
    state "read_groups<br/>read_controlled_vocabularies<br/>read_data_models" as read
    state "input_problems" as validate
    state "Failure" as failure
    state "empty Success" as dry
    state "write step" as write
    state "to_result" as toresult
    state "Success or PartialSuccess" as result
    [*] --> iri
    iri --> failure: no project, or error of the server
    iri --> read
    read --> failure: error of the server
    read --> validate: ExistingItems
    validate --> failure: problems
    validate --> dry: dry_run
    validate --> write: no problems, WriteContext
    write --> toresult: StepResult, or the error of the server
    toresult --> result
```

- `project_iri` and the reads are in `_create/existing.py`. The other operations also use `project_iri`.
- `ExistingItems` holds only the items that the operation reads.
  The validation uses them to resolve references, and the write step uses them to skip the items that exist.
- `input_problems` (`_create/validation.py`) joins `validate()` of each item, `check_complete_input` and
  `unsupported_problems`.
- `WriteContext` (`_create/models/steps.py`) holds what each write step needs: the session, the project IRI, the input,
  the existing items and the receiver of the progress events.

## The Steps of Each Operation

| Operation                                                                                            | Steps in `_create/writes.py` or its own code                                        |
| ---------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| [`create_project`][dsp_vre._project.operations.create_project]                                       | `new_project`                                                                       |
| [`set_legal_settings`][dsp_vre._project.operations.set_legal_settings]                               | Its own code in `project/legal.py`                                                  |
| [`set_permission_settings`][dsp_vre._permissions.operations.set_permission_settings]                 | `read_group_doaps`, `replace_group_doaps` (`_create/server/default_permissions.py`) |
| [`add_controlled_vocabulary`][dsp_vre._controlled_vocabularies.operations.add_controlled_vocabulary] | `controlled_vocabularies`                                                           |
| [`add_group`][dsp_vre._permissions.operations.add_group]                                             | `groups`                                                                            |
| [`add_user`][dsp_vre._permissions.operations.add_user]                                               | `write_users` (`_create/users.py`)                                                  |
| [`add_membership`][dsp_vre._permissions.operations.add_membership]                                   | `read_membership_targets`, `write_memberships` (`_create/users.py`)                 |
| [`add_data_model`][dsp_vre._data_model.operations.add_data_model]                                    | `data_model_items`: data models, classes, properties, cardinalities, overrules      |

The domain pages show the conversions of each step:
[Project](../project.md), [Permissions](../permissions.md), [Data model](../data-model.md) and
[Controlled vocabularies](../controlled-vocabularies.md).
An error of the server stops the operation. See [Problems](../working-with-dsp-vre/problems.md).
