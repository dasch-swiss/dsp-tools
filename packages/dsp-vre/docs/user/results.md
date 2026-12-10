# Results and Problems

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.

## Result

`Result` is `Success | PartialSuccess | Failure`:

| Type             | Meaning                                  | Fields                         |
| ---------------- | ---------------------------------------- | ------------------------------ |
| `Success`        | All items are written or exist.          | `created`, `skipped`           |
| `PartialSuccess` | The run wrote some items. Others failed. | `created`, `skipped`, `failed` |
| `Failure`        | The run wrote nothing.                   | `problems`                     |

- `CreatedItem` holds the `context` of the item and its `iri` on the server.
  An item without its own IRI gets the IRI of its owner. For example, a membership gets the IRI of the user.
- `SkippedItem` holds the `context` of an item that exists on the server.

## Problems

`ProblemDetails` holds one issue of one item:

- `detail` says what is wrong, for example `DuplicateName` or `RejectedByServer`.
- `context` says where, for example `GroupContext(name="editors")` or a `ClassName`.

`to_string()` gives a message for a person. `to_dict()` gives a dict for JSON or for a log.

Each item has a `validate()` method. It returns the problems of the item alone.
`set_up_project` also validates the references between the items. You do not need to call `validate()` before it.

## Progress Events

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

::: dsp_vre.models.problems

::: dsp_vre.models.problem_types

::: dsp_vre.models.contexts
