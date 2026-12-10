# Progress

Each step makes a `StepTracker` (`_create/progress.py`) with the number of its items.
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

The steps send their events in the order of `ProgressStep`:
`VALIDATION`, `PROJECT`, `CONTROLLED_VOCABULARIES`, `GROUPS`, `USERS`, `MEMBERSHIPS`, `DATA_MODELS`, `CLASSES`,
`PROPERTIES`, `CARDINALITIES`, `PERMISSIONS`.
`VALIDATION` and `PROJECT` have one item.
`PERMISSIONS` has one item, or none if `add_to_project` has no settings and no overrules.
`add_to_project` sends `PROJECT` only if the input has legal settings, which it reports as skipped.
