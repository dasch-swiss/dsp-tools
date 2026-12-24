# Progress

`on_progress` gets the progress events of an operation. The type of the event depends on the type of the
[result](results.md).

## Progress of a Report

An operation that returns a [`Report`][dsp_vre.vre_results.Report] sends one [`Progress`][dsp_vre.vre_results.Progress]
for each entry, also for a write that it did not try. The event holds the entry, the count and the total.
If the callback raises an exception, the run continues and sends no more events.

## Progress of a SummaryResult

An operation that returns a [`SummaryResult`][dsp_vre.vre_results.SummaryResult] sends these events:

- [`StepStarted(step, total)`][dsp_vre.vre_results.StepStarted], before the first item of a step.
- [`ItemDone(step, done, total)`][dsp_vre.vre_results.ItemDone], after each item.
  An item that exists is also done.
- [`StepFinished(step)`][dsp_vre.vre_results.StepFinished], after the last item.

A step without items sends no events.
The steps are the members of [`ProgressStep`][dsp_vre.vre_results.ProgressStep].
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] sends several steps, each other operation one step.

```python
{% include "../../examples/progress.py" %}
```

## Reference

::: dsp_vre.vre_results.ProgressStep

::: dsp_vre.vre_results.StepStarted

::: dsp_vre.vre_results.ItemDone

::: dsp_vre.vre_results.StepFinished

::: dsp_vre.vre_results.ProgressEvent
