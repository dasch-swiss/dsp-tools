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
| [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model]                                        | [`Result`](#result) with a [`Report`](#report)                                             |
| [`validate_data_model`][dsp_vre.vre_data_model.validate_data_model]                                                    | [`Result`](#result) with a [`DataModelPreview`][dsp_vre.vre_data_model.DataModelPreview]   |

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

### The Entries of an Item

An item can have several entries, because one entry is one write. `item` is the item of the input, `step` is the write:

```python
{% include "../../examples/read_report.py" %}
```

This is an example of a report. The data model and the private class `Book` exist on the server, but `Book` has another
visibility there. The server rejects the property `hasTitle`:

| `step`                          | `item`                | Outcome                                                                          |
| ------------------------------- | --------------------- | -------------------------------------------------------------------------------- |
| `data_model='biblio'`           | `data_model='biblio'` | [`Existing`][dsp_vre.vre_results.Existing]                                       |
| `biblio:Book`                   | `biblio:Book`         | [`Existing`][dsp_vre.vre_results.Existing]                                       |
| `visibility of biblio:Book`     | `biblio:Book`         | [`VisibilityMismatch`][dsp_vre.vre_results.VisibilityMismatch]                   |
| `biblio:hasTitle`               | `biblio:hasTitle`     | [`Rejected`][dsp_vre.vre_results.Rejected]                                       |
| `biblio:Book / biblio:hasTitle` | `biblio:Book`         | [`NotAttempted`][dsp_vre.vre_results.NotAttempted], blocked by `biblio:hasTitle` |

No write needs the visibility. Thus the operation tries the property after the visibility failed.
The class is not complete, because two of its entries failed.

### Preview

[`validate_data_model`][dsp_vre.vre_data_model.validate_data_model] writes nothing, thus it returns no report.
Its value is a [`DataModelPreview`][dsp_vre.vre_data_model.DataModelPreview]. Like a report, it can hold problems:
`expect()` then raises the exception of the first one. To read all problems, use `match` or `isinstance` on the result,
as in this [example](../data-model.md#validate-before-you-write).

## Handle a Result

Select the way that fits your code:

| You want to                            | Use                                                                                                                     |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| End the script at each problem         | `expect()`, as in the [example](../workflows/set-up-project.md#example)                                                 |
| Read a report that can hold failures   | `expect_report()`, as in the [script above](#the-entries-of-an-item)                                                    |
| Continue if an item exists             | An operation with `or_skip` or `or_ensure` in its name, for example for [users](../permissions.md#users-that-can-exist) |
| React to one problem that you expect   | `expect()` with the [exception of the problem](exceptions.md#one-expected-problem)                                      |
| React to each problem, checked by mypy | `match`, as in the script below                                                                                         |

The script handles each kind of problem of the operation, and one kind of the report. A second `match` with
`assert_never` on the problems of the report handles all of them.
The problem of a [`Failure`][dsp_vre.vre_results.Failure] needs a `match` of its own, because mypy does not narrow
`case Failure(problem=InvalidInput())`:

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
