# Problems

The server code reports problems in three ways: exceptions of the clients, `CollectedProblems`, and a `bool`.
Each step converts them into [`ProblemDetails`][dsp_vre.vre_results.ProblemDetails] in a `StepResult`.

```mermaid
---
title: Problems to SummaryResult
---
stateDiagram-v2
    state "validation_problems" as validation
    state "exception in SERVER_ERRORS" as exception
    state "server_problem" as server_problem
    state "ServerUnreachable or RejectedByServer<br/>with ServerContext" as server_detail
    state "UnableToCreateProjectError<br/>ProjectExists" as project_failed
    state "CollectedProblems" as collected
    state "rejections" as rejections
    state "RejectedByServer<br/>with the context of the item" as item_detail
    state "False" as false
    state "rejection" as rejection
    state "StepResult.failed" as failed
    state "to_result" as to_result
    state "SummaryFailure" as failure
    state "PartialSuccess" as partial
    validation --> failure: problems
    exception --> server_problem
    server_problem --> server_detail
    server_detail --> failure: before the first write
    server_detail --> failed: during the writes<br/>stops the run
    project_failed --> failure
    collected --> rejections: listed
    rejections --> item_detail
    item_detail --> failed
    false --> rejection
    rejection --> failed
    failed --> to_result
    to_result --> partial
```

- `rejections` maps the object that the server code names (an IRI, a name, or `"class / property"` for a
  cardinality) to the public [`Context`][dsp_vre.vre_results.Context]. A problem of an unknown object gets
  `context=None`, and its reason names the
  object.
- `to_result` gives [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] if a step has a failed item. Otherwise it
  gives [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess].
  Only the validation, the read before the writes and the project step give a
  [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
