# Set Up a Project

To set up a project, call the operations in the order of this page.
The domain pages describe the items:
[Project](../project.md), [Permissions](../permissions.md), [Data model](../data-model.md) and
[Controlled vocabularies](../controlled-vocabularies.md).

## Order of the Operations

An item can refer to other items. The server must hold each item that an item refers to.
Thus an arrow goes from an operation to an operation that must come after it.

```mermaid
flowchart LR
    project[create_project]
    legal[set_legal_settings]
    perms[set_permission_settings]
    group[create_or_skip_groups]
    user[create_or_ensure_users]
    membership[add_or_skip_memberships]
    cv[add_controlled_vocabulary]
    datamodel[add_data_model]
    project -.-> legal
    project --> perms
    project --> group
    project --> cv
    project --> membership
    user --> membership
    group --> membership
    cv --> datamodel
    project --> datamodel
```

[`create_project`][dsp_vre.vre_project.create_project] also takes the legal settings.
Thus the dashed arrow is optional: call [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] to change them
later.
[`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] needs no project.
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the data models, their properties and classes
together.

## Example

The example creates a project with one item of each kind in the diagram.

```python
{% include "../../examples/set_up_project.py" %}
```

[`connect`][dsp_vre.vre_session.connect] and the operations for the project, the permission settings, the groups, the
users and the memberships return a [`Result`][dsp_vre.vre_results.Result]. `expect()` raises an exception for a problem.
Each other operation returns a [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess],
a [`PartialSuccess`][dsp_vre.vre_results.PartialSuccess] or a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
The `match` statement covers these cases.

## Items That Exist

If the project exists, [`create_project`][dsp_vre.vre_project.create_project] in the example raises an exception.
To run the script again, use [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project].
It does not change the legal settings of a project that exists.
The page [Project](../project.md#server-operations) shows the difference.

The operations with `or_skip` or `or_ensure` in their name accept an item that exists. Its entry in the report is
[`Existing`][dsp_vre.vre_results.Existing].
[`add_data_model`][dsp_vre.vre_data_model.add_data_model] and
[`add_controlled_vocabulary`][dsp_vre.vre_controlled_vocabularies.add_controlled_vocabulary] do not change an item that
exists. The result lists it in `skipped`.
The section "Server Operations" of each domain page says when an item exists.

## Errors

Each operation validates its input first. If the input has a problem, the operation writes nothing.

The rules of a [`Result`][dsp_vre.vre_results.Result] and its report are on the page
[Results](../working-with-dsp-vre/results.md#result).
These rules apply to the operations that return a [`SummaryResult`][dsp_vre.vre_results.SummaryResult]:

A problem of the input gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
An operation on a project that does not exist gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] with
[`ProjectNotFound`][dsp_vre.vre_results.ProjectNotFound].

An error of the server before the first write gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].
An error during the writes stops the operation. The result is a
[`PartialSuccess`][dsp_vre.vre_results.PartialSuccess].
It holds the items of the complete steps and the problem of the server.
Call the operation with the same input to add the rest. The items that exist are skipped.

[`add_data_model`][dsp_vre.vre_data_model.add_data_model] takes `dry_run=True`: it validates the input against
the server and writes nothing.

!!! attention

    If the server stops [`add_data_model`][dsp_vre.vre_data_model.add_data_model] during the classes, the
    classes that it created get no cardinalities
    on the next call.

## Not Supported Yet

The input can describe some features that the operations cannot write yet.
The validation reports them as [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet], and the operation writes
nothing:

| Feature                                                                   | Context of the problem                                       |
| ------------------------------------------------------------------------- | ------------------------------------------------------------ |
| [`ProjectRole.READ`][dsp_vre.vre_permissions.ProjectRole] in a membership | [`MembershipContext`][dsp_vre.vre_results.MembershipContext] |
| A cardinality with `visibility=PRIVATE`                                   | The class                                                    |
| `file_visibility=PRIVATE` on a class with a file                          | The class                                                    |
