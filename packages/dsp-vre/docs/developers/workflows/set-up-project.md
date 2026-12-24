# Set Up a Project

The user guide gives the order of the operations.
Each operation has its own code, in the module of its domain. Each one reads only what it needs from the server.

The operations for the project, its legal and permission settings, the users, the groups, the memberships and the
controlled vocabularies run a plan of steps on [the core](../working-with-dsp-vre/architecture.md#the-core).
Their plans are on the pages [Project](../project.md), [Permissions](../permissions.md) and
[Controlled vocabularies](../controlled-vocabularies.md).
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] returns a
[`SummaryResult`][dsp_vre.vre_results.SummaryResult] and works as this page shows:

```mermaid
---
title: add_data_model on a project that exists
---
stateDiagram-v2
    state "project_iri" as iri
    state "read_data_models" as read
    state "input_problems" as validate
    state "SummaryFailure" as failure
    state "empty SummarySuccess" as dry
    state "write step" as write
    state "to_result" as toresult
    state "SummarySuccess or PartialSuccess" as result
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

- `project_iri` and the read are in `_create/existing.py`.
- `ExistingItems` holds only the items that the operation reads.
  The validation uses them to resolve references, and the write step uses them to skip the items that exist.
- `input_problems` (`_create/validation.py`) joins `validate()` of each item, `check_complete_input` and
  `unsupported_problems`.
- `WriteContext` (`_create/models/steps.py`) holds what each write step needs: the session, the project IRI, the input,
  the existing items and the receiver of the progress events.

The steps of the writes are in `data_model_items` (`_create/writes.py`): data models, classes, properties,
cardinalities and overrules. The page [Data model](../data-model.md) shows the conversions of each step.
An error of the server stops the operation. See [Problems](../working-with-dsp-vre/problems.md).
