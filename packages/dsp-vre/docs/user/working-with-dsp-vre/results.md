# Results

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.
Use `match` on the result. See the [example](../workflows/set-up-project.md#example).

`Result[P]` is `Success | PartialSuccess[P] | Failure[P]`:

| Type             | Meaning                                  | Fields                         |
| ---------------- | ---------------------------------------- | ------------------------------ |
| `Success`        | All items are written or exist.          | `created`, `skipped`           |
| `PartialSuccess` | The run wrote some items. Others failed. | `created`, `skipped`, `failed` |
| `Failure`        | The run wrote nothing.                   | `problems`                     |

- `CreatedItem` holds the `context` of the item and its `iri` on the server.
  An item without its own IRI gets the IRI of its owner. For example, a membership gets the IRI of the user.
- `SkippedItem` holds the `context` of an item that exists on the server.
- `failed` and `problems` hold `ProblemDetails`. See [Problems](problems.md).

`P` is the union of the problem kinds that the operation can return, for example
`create_project()` returns `Result[CreateProjectProblem]`.
[Problems per operation](problems-per-operation.md) lists the kinds of each operation.
A function that takes the results of several operations uses `Result[ProblemType]`.

## Reference

::: dsp_vre._models.results
    options:
        members: ["CreatedItem", "SkippedItem", "Success", "PartialSuccess", "Failure", "Result"]
