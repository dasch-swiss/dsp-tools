# Progress

`on_progress` gets the progress events of `set_up_project` and `add_to_project`:

- `StepStarted(step, total)`, before the first item of a step.
- `ItemDone(step, done, total)`, after each item. An item that exists is also done.
- `StepFinished(step)`, after the last item.

A step without items sends no events. The steps are the members of `ProgressStep`, in their order.

```python
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressEvent


def print_progress(event: ProgressEvent) -> None:
    if isinstance(event, ItemDone):
        print(f"{event.step.name}: {event.done}/{event.total}")


set_up_project(session, project=..., on_progress=print_progress)
```

## Reference

::: dsp_vre.models.results
    options:
        members: ["ProgressStep", "StepStarted", "ItemDone", "StepFinished", "ProgressEvent"]
