# Results

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.
See the [example](../workflows/set-up-project.md#example).

The type of the result depends on the operation:

| Operation                                                          | Type of the result                                                                                                             |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| [`connect`][dsp_vre.vre_session.connect]                           | [`Result`](#result)                                                                                                            |
| [`allowed_operations`][dsp_vre.vre_permissions.allowed_operations] | A `frozenset` of [`Operation`][dsp_vre.vre_permissions.Operation], or a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] |
| Each other operation                                               | [`SummaryResult`](#summaryresult)                                                                                              |

## Result

A [`Result`][dsp_vre.vre_results.Result] is one of these types:

| Type                                     | Meaning                     | Field     |
| ---------------------------------------- | --------------------------- | --------- |
| [`Success`][dsp_vre.vre_results.Success] | The operation has a value.  | `value`   |
| [`Failure`][dsp_vre.vre_results.Failure] | The operation has no value. | `problem` |

The signature of the operation names the type of the value and each kind of problem that the operation can return.
A caller has two ways to use a result:

- `expect()` gives the value. For a [`Failure`][dsp_vre.vre_results.Failure], it raises an [exception](exceptions.md).
- `match` on the result handles each case. With `assert_never` in the last case, mypy reports a kind of problem that
  the `match` does not handle.

[`Stopped`][dsp_vre.vre_results.Stopped] is the problem of an operation that a defect ended, for example a lost
connection.
It holds the defect as `cause`, and a [`Report`][dsp_vre.vre_results.Report] with one
[`Entry`][dsp_vre.vre_results.Entry] for each step.
The report is empty if the operation had no steps.
`to_string()` of a report gives a message for a person, with the outcome of each step.

## SummaryResult

[`SummaryResult`][dsp_vre.vre_results.SummaryResult] is a [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess],
a [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] or a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure]:

| Type                                                   | Meaning                                  | Fields                                    |
| ------------------------------------------------------ | ---------------------------------------- | ----------------------------------------- |
| [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess] | All items are written or exist.          | `created`, `updated`, `skipped`           |
| [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] | The run wrote some items. Others failed. | `created`, `updated`, `skipped`, `failed` |
| [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] | The run wrote nothing.                   | `problems`                                |

The rules of all operations:

- An operation validates the input and reads the server before the first write.
  A problem there gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure], and nothing is written.
- An error of the server during the writes stops the run and gives a
  [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess].
  The same call again writes the missing items.
  [`create_project`][dsp_vre.vre_project.create_project] writes one item only:
  an error of the server there gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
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

::: dsp_vre.vre_results.Result

::: dsp_vre.vre_results.Success

::: dsp_vre.vre_results.Failure

::: dsp_vre.vre_results.Report

::: dsp_vre.vre_results.Entry

::: dsp_vre.vre_results.Created

::: dsp_vre.vre_results.Written

::: dsp_vre.vre_results.Existing

::: dsp_vre.vre_results.Done

::: dsp_vre.vre_results.Progress

::: dsp_vre.vre_results.CreatedItem

::: dsp_vre.vre_results.UpdatedItem

::: dsp_vre.vre_results.SkippedItem

::: dsp_vre.vre_results.SummarySuccess

::: dsp_vre.vre_results.PartialSuccess

::: dsp_vre.vre_results.SummaryFailure

::: dsp_vre.vre_results.SummaryResult
