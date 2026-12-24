# Progress

`on_progress` gets the progress events of an operation.

An operation that returns a [`Report`][dsp_vre.vre_results.Report] sends one [`Progress`][dsp_vre.vre_results.Progress]
for each entry, also for a write that it did not try. The event holds the entry, the count and the total.
If the callback raises an exception, the run continues and sends no more events.

```python
{% include "../../examples/progress.py" %}
```

## Reference

::: dsp_vre.vre_results.ProgressStep

::: dsp_vre.vre_results.StepStarted

::: dsp_vre.vre_results.ItemDone

::: dsp_vre.vre_results.StepFinished

::: dsp_vre.vre_results.ProgressEvent
