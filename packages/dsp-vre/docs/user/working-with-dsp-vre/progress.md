# Progress

`on_progress` gets the progress events of an operation:

- [`StepStarted(step, total)`][dsp_vre._models.results.StepStarted], before the first item of a step.
- [`ItemDone(step, done, total)`][dsp_vre._models.results.ItemDone], after each item.
  An item that exists is also done.
- [`StepFinished(step)`][dsp_vre._models.results.StepFinished], after the last item.

A step without items sends no events.
The steps are the members of [`ProgressStep`][dsp_vre._models.results.ProgressStep].
[`add_data_model`][dsp_vre._data_model.operations.add_data_model] sends several steps, each other operation one step.

```python
{% include "../../examples/progress.py" %}
```

## Reference

::: dsp_vre._models.results
    options:
        members: ["ProgressStep", "StepStarted", "ItemDone", "StepFinished", "ProgressEvent"]
