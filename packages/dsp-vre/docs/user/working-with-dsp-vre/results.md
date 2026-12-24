# Results

Each operation returns a result. It does not raise an exception for invalid input or for an error of the server.
A wrong type of an argument raises a `TypeError` when you build the item.
See the [example](../workflows/set-up-project.md#example).

The type of the result depends on the operation:

| Operation                                                                                                              | Type of the result                                                                         |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| [`connect`][dsp_vre.vre_session.connect]                                                                               | [`Result`](#result) with a [`Session`][dsp_vre.vre_session.Session]                        |
| [`create_project`][dsp_vre.vre_project.create_project]                                                                 | [`Result`](#result) with a [`Report`](#report)                                             |
| [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project]                                                 | [`Result`](#result) with a [`Report`](#report)                                             |
| [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]                                                         | [`Result`](#result) with a [`Report`](#report)                                             |
| [`create_users`][dsp_vre.vre_permissions.create_users]                                                                 | [`Result`](#result) with a [`Report`](#report)                                             |
| [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users]                                                 | [`Result`](#result) with a [`Report`](#report)                                             |
| [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users]                                             | [`Result`](#result) with a [`Report`](#report)                                             |
| [`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups]                                               | [`Result`](#result) with a [`Report`](#report)                                             |
| [`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships]                                           | [`Result`](#result) with a [`Report`](#report)                                             |
| [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]                                           | [`Result`](#result) with a [`Report`](#report)                                             |
| [`allowed_operations`][dsp_vre.vre_permissions.allowed_operations]                                                     | [`Result`](#result) with a `frozenset` of [`Operation`][dsp_vre.vre_permissions.Operation] |
| [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies] | [`Result`](#result) with a [`Report`](#report)                                             |
| Each other operation                                                                                                   | [`SummaryResult`](#summaryresult)                                                          |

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

### Report

An operation that writes returns a [`Report`][dsp_vre.vre_results.Report] as the value of the
[`Success`][dsp_vre.vre_results.Success]. The report has one [`Entry`][dsp_vre.vre_results.Entry] for each write.
The rules are:

- The report can hold failures. `expect()` then raises the exception of the first one.
- `expect_report()` gives the report, also if it holds failures. `failed` lists all of them.
- A failure blocks only the writes that need the failed one.
  A blocked write is [`NotAttempted`][dsp_vre.vre_results.NotAttempted].
- [`InvalidInput`][dsp_vre.vre_results.InvalidInput], [`NotFound`][dsp_vre.vre_results.NotFound] and
  [`MissingRight`][dsp_vre.vre_results.MissingRight] as the problem of the operation mean that it wrote nothing.

[`Stopped`][dsp_vre.vre_results.Stopped] is the problem of an operation that a defect ended, for example a lost
connection.
It holds the defect as `cause`, and a [`Report`][dsp_vre.vre_results.Report] with one
[`Entry`][dsp_vre.vre_results.Entry] for each step.
The report is empty if the operation had no steps.
`to_string()` of a report gives a message for a person, with the outcome of each step.

## SummaryResult

[`SummaryResult`][dsp_vre.vre_results.SummaryResult] is a [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess],
a [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] or a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure]:

| Type                                                   | Meaning                                  | Fields                         |
| ------------------------------------------------------ | ---------------------------------------- | ------------------------------ |
| [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess] | All items are written or exist.          | `created`, `skipped`           |
| [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] | The run wrote some items. Others failed. | `created`, `skipped`, `failed` |
| [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] | The run wrote nothing.                   | `problems`                     |

The rules of the operations that return a [`SummaryResult`][dsp_vre.vre_results.SummaryResult]:

- An operation validates the input and reads the server before the first write.
  A problem there gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure], and nothing is written.
- An error of the server during the writes stops the run and gives a
  [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess].
  The same call again writes the missing items.
- An item that exists on the server is listed in `skipped`. The reference of each operation says when an item exists.
- The `add_*` operations remove nothing.

- [`CreatedItem`][dsp_vre.vre_results.CreatedItem] holds the `context` of the item and its `iri` on the server.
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

::: dsp_vre.vre_results.SkippedItem

::: dsp_vre.vre_results.SummarySuccess

::: dsp_vre.vre_results.PartialSuccess

::: dsp_vre.vre_results.SummaryFailure

::: dsp_vre.vre_results.SummaryResult
