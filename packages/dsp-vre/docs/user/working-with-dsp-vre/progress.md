# Progress

`on_progress` gets the progress events of an operation:

- `StepStarted(step, total)`, before the first item of a step.
- `ItemDone(step, done, total)`, after each item. An item that exists is also done.
- `StepFinished(step)`, after the last item.

A step without items sends no events. The steps are the members of `ProgressStep`.
`add_data_model` sends several steps, each other operation one step.

```python
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressEvent


def print_progress(event: ProgressEvent) -> None:
    if isinstance(event, ItemDone):
        print(f"{event.step.name}: {event.done}/{event.total}")


add_group(session, shortcode=..., groups=..., on_progress=print_progress)
```

## Reference

::: dsp_vre.models.results
    options:
        members: ["ProgressStep", "StepStarted", "ItemDone", "StepFinished", "ProgressEvent"]
