# Problems

A primitive returns each problem as a [`Failure`][dsp_vre.vre_results.Failure] and raises each defect.
`refused_write` in `_core/refusals.py` finds the problem of a write that the server refused:

```mermaid
---
title: The problem of a refused write
---
stateDiagram-v2
    state "status code" as status <<choice>>
    state "find_reason reads the server" as reason
    state "UnexpectedStatusError" as defect
    state "a precise problem,<br/>for example AlreadyExists or NotFound" as precise
    state "MissingRight" as right
    state "Rejected with the message of the server" as rejected
    [*] --> status
    status --> reason: 400, 403 or a rejection of this request
    status --> defect: else
    reason --> precise: found a reason
    reason --> right: no reason, 403
    reason --> rejected: no reason, else
```

- DSP-API often does not say why it refused a write, thus the primitive must read. The changes of DSP-API that would
  make this read unnecessary are in the Linear issue [DEV-8714](https://linear.app/dasch/issue/DEV-8714).
- The read comes only after a refusal. A write that succeeds needs one request.
- `call` raises the other defects: a lost connection, a login that is not valid, and a 5xx.
- `run_steps` catches a defect. The operation then returns [`Stopped`][dsp_vre.vre_results.Stopped].
