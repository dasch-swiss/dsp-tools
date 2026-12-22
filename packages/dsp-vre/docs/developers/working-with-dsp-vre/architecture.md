# Architecture

The public modules `vre_*` re-export the dataclasses, the factories and the operations of the internal domain
packages, for example `_project/`.
Two internal packages do the work for the operations:

- `_core/` holds the result model, the run of the steps and the requests.
  [`connect`][dsp_vre.vre_session.connect] uses it.
- The engine package `_create/` writes the items of the operations that return a
  [`SummaryResult`][dsp_vre.vre_results.SummaryResult].

The boundaries are in `ARCH-MAP.md` at the root of the repository.

## The Core

| Module                | Content                                                                                       |
| --------------------- | --------------------------------------------------------------------------------------------- |
| `_core/models/`       | The results, problems, exceptions, the report, the steps and the answers of the server        |
| `_core/http.py`       | `call` sends one request. `log_in` gets a token. Both raise defects.                          |
| `_core/refusals.py`   | The problem of a write that the server refused                                                |
| `_core/run.py`        | `run_steps` runs the plan of an operation. `skip_existing` and `treat_existing` map a result. |
| `_core/validation.py` | `invalid_input` makes one failure of all problems of the input                                |

A primitive does one write with `call`. It returns a problem and raises a defect.
An operation makes one plan of steps, and each step calls one primitive.
The step of a controlled vocabulary that exists also reads its nodes.
`run_steps` puts the steps in the order of their dependencies, depth first, and gives each step an outcome:

```mermaid
---
title: Outcome of one step
---
stateDiagram-v2
    state "defect before this step?" as stopped <<choice>>
    state "a needed step has no success?" as blocked <<choice>>
    state "NotAttempted with blocked_by" as named
    state "NotAttempted without blocked_by" as unnamed
    state "the primitive runs" as run
    [*] --> blocked
    blocked --> named: a needed step failed
    blocked --> stopped: else
    stopped --> unnamed: a defect ended the run
    stopped --> run: else
    run --> Success
    run --> Failure: a problem
    run --> OutcomeUnknown: a defect, ends the run
```

- A step gives a value to a later step with `KnownValues`, for example the version of a data model.
- Each entry of the report has one progress event, also a step that did not run.
- An exception of the progress callback goes into the log. The run continues without more events.
- `call` sends no request again after a lost connection or a 5xx. After a 401 it logs in again one time.
  It then sends only a read again, because the server can have processed a write.

## The Engine

The server code in `_create/server/` and `_create/serialisation/` is a copy of the code of `dsp-tools create`.
It does not know the public dataclasses. Two modules connect the two sides:

- `_create/to_parsed.py` converts the public dataclasses into the `Parsed*` models of the server code.
  The domain pages show the conversions of each domain.
- `_create/to_result.py` converts the outcome of the server code into the public
  [`SummaryResult`][dsp_vre.vre_results.SummaryResult].
  See [Problems](problems.md).

These conversions of `to_parsed` are the same in all domains:

| Public value                                                                                                               | Server value                                                                       |
| -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| [`Label`][dsp_vre.vre_texts.Label], [`Comment`][dsp_vre.vre_texts.Comment], [`Description`][dsp_vre.vre_texts.Description] | `{lang: text}` without the empty languages (`_texts`). An empty comment is `None`. |

The decisions about the interface are in [ADR 0001](../adr/0001-public-interface.md).
The design of `create` is in `create-interface.md` and `create-usage.md`, in the `docs/` folder of this package on
GitHub.
