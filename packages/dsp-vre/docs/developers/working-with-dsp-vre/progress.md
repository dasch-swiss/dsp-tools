# Progress

An operation on [the core](architecture.md#the-core) sends one [`Progress`][dsp_vre.vre_results.Progress] for each
entry of its report. `run_steps` sends it.

In each other operation, each step makes a `StepTracker` (`_create/models/steps.py`) with the number of its items.
The step gives `tracker.item_done` to the server code as the `on_item_done` callback.
An item that exists or that the step skips counts as done at once.

```mermaid
---
title: Events of one step
---
stateDiagram-v2
    state "StepTracker(step, total)" as tracker
    state "no events" as none
    [*] --> tracker
    tracker --> none: start, total is 0
    tracker --> StepStarted: start, total is above 0
    StepStarted --> ItemDone: item_done
    ItemDone --> ItemDone: item_done, done is below total
    ItemDone --> StepFinished: done is total
    StepFinished --> [*]
```

Each of these operations sends the events of its step: `PERMISSIONS`, `CONTROLLED_VOCABULARIES`, `GROUPS`, `USERS` or
`MEMBERSHIPS`.
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] sends `DATA_MODELS`, `CLASSES`, `PROPERTIES`,
`CARDINALITIES`, then `PERMISSIONS` for the overrules.
Its `PERMISSIONS` has one item, or none if the input has no overrules.
The `PERMISSIONS` of [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] has one item.
