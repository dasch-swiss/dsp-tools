# Results

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.
Use `match` on the result. See the [example](../workflows/set-up-project.md#example).

`Result[P]` is `Success | PartialSuccess[P] | Failure[P]`:

| Type             | Meaning                                  | Fields                                    |
| ---------------- | ---------------------------------------- | ----------------------------------------- |
| `Success`        | All items are written or exist.          | `created`, `updated`, `skipped`           |
| `PartialSuccess` | The run wrote some items. Others failed. | `created`, `updated`, `skipped`, `failed` |
| `Failure`        | The run wrote nothing.                   | `problems`                                |

The rules of all operations:

- An operation validates the input and reads the server before the first write.
  A problem there gives a `Failure`, and nothing is written.
- An error of the server during the writes stops the run and gives a `PartialSuccess`.
  The same call again writes the missing items.
  `create_project` writes one item only: an error of the server there gives a `Failure`.
- An item that exists on the server is listed in `skipped`. The reference of each operation says when an item exists.
- The `add_*` operations remove nothing.
  `add_membership` adds the missing parts to a membership that exists and lists it in `updated`.

- `CreatedItem` holds the `context` of the item and its `iri` on the server.
  An item without its own IRI gets the IRI of its owner. For example, a membership gets the IRI of the user.
- `UpdatedItem` holds the `context` and the `iri` of an item on the server that the run added parts to.
- `SkippedItem` holds the `context` of an item that exists on the server.
- `failed` and `problems` hold `ProblemDetails`. See [Problems](problems.md).

`Result` in the reference below says what `P` is.

## Example

```python
{% include "../../examples/handle_problems.py" %}
```

## Reference

::: dsp_vre._models.results
    options:
        members: ["CreatedItem", "UpdatedItem", "SkippedItem", "Success", "PartialSuccess", "Failure", "Result"]
