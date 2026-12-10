# Set Up a Project

`set_up_project` and `add_to_project` (`set_up.py`) give their input to `pipeline.run` (`_create/pipeline.py`).

```mermaid
---
title: One run of set_up_project or add_to_project
---
stateDiagram-v2
    state "set_up_project<br/>add_to_project" as entry
    state "RunInput" as runinput
    state "read_project_on_server" as read
    state "validation_problems" as validate
    state "Failure" as failure
    state "empty Success" as dry
    state "_write" as write
    state "_project_items" as items
    state "to_result" as toresult
    state "Success or PartialSuccess" as result
    [*] --> entry
    entry --> runinput: public dataclasses
    runinput --> read
    read --> failure: error of the server
    read --> validate: ProjectOnServer
    validate --> failure: problems
    validate --> dry: dry_run
    validate --> write: no problems
    write --> failure: project step fails
    write --> items: WriteContext
    items --> toresult: one StepResult for each step
    toresult --> result
```

- `RunInput` (`_create/validation.py`) holds the `Project` (`None` for `add_to_project`), the legal settings and a
  `ProjectInput` with all other items.
- `ProjectOnServer` (`_create/models/server_project_info.py`) holds the project IRI, the `ExistingItems` and the
  members of the project.
  The validation uses it to resolve references, and the writes use it to skip the items that exist.
- `validation_problems` joins the existence check, `validate()` of each item, `check_complete_input` and
  `unsupported_problems`.
- `WriteContext` (`_create/writes.py`) holds what each step needs: the session, the project IRI, the input,
  the existing items, `ProjectIris` and the receiver of the progress events.

## Steps

`_project_items` runs one step for each domain item, in the order of `ProgressStep`.
Each step returns a `StepResult`. The domain pages show the conversions of each step:

1. Controlled vocabularies: [Controlled vocabularies](../controlled-vocabularies.md)
2. Groups, users, memberships: [Permissions](../permissions.md)
3. Data models, classes, properties, cardinalities: [Data model](../data-model.md)
4. Default permissions or overrules: [Permissions](../permissions.md#default-permissions)

The project step runs before them, in `_write`. See [Project](../project.md).
An error of the server stops the run. See [Problems](../working-with-dsp-vre/problems.md).
