# Results

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.
Use `match` on the result. See the [example](../workflows/set-up-project.md#example).

[`Result`][dsp_vre.vre_results.Result] is a [`Success`][dsp_vre.vre_results.Success],
a [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] or a [`Failure`][dsp_vre.vre_results.Failure]:

| Type                                                   | Meaning                                  | Fields                                    |
| ------------------------------------------------------ | ---------------------------------------- | ----------------------------------------- |
| [`Success`][dsp_vre.vre_results.Success]               | All items are written or exist.          | `created`, `updated`, `skipped`           |
| [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] | The run wrote some items. Others failed. | `created`, `updated`, `skipped`, `failed` |
| [`Failure`][dsp_vre.vre_results.Failure]               | The run wrote nothing.                   | `problems`                                |

The rules of all operations:

- An operation validates the input and reads the server before the first write.
  A problem there gives a [`Failure`][dsp_vre.vre_results.Failure], and nothing is written.
- An error of the server during the writes stops the run and gives a
  [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess].
  The same call again writes the missing items.
  [`create_project`][dsp_vre.vre_project.create_project] writes one item only:
  an error of the server there gives a [`Failure`][dsp_vre.vre_results.Failure].
- An item that exists on the server is listed in `skipped`. The reference of each operation says when an item exists.
- The `add_*` operations remove nothing.
  [`add_membership`][dsp_vre.vre_permissions.add_membership] adds the missing parts to a membership that exists
  and lists it in `updated`.

- [`CreatedItem`][dsp_vre.vre_results.CreatedItem] holds the `context` of the item and its `iri` on the server.
  An item without its own IRI gets the IRI of its owner. For example, a membership gets the IRI of the user.
- [`UpdatedItem`][dsp_vre.vre_results.UpdatedItem] holds the `context` and the `iri` of an item on the server
  that the run added parts to.
- [`SkippedItem`][dsp_vre.vre_results.SkippedItem] holds the `context` of an item that exists on the server.
- `failed` and `problems` hold [`ProblemDetails`][dsp_vre.vre_results.ProblemDetails]. See [Problems](problems.md).

## Example

```python
{% include "../../examples/handle_problems.py" %}
```

## Reference

::: dsp_vre.vre_results.CreatedItem

::: dsp_vre.vre_results.UpdatedItem

::: dsp_vre.vre_results.SkippedItem

::: dsp_vre.vre_results.Success

::: dsp_vre.vre_results.PartialSuccess

::: dsp_vre.vre_results.Failure

::: dsp_vre.vre_results.Result
