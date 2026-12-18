# Set Up a Project

Each operation writes one kind of item. To set up a project, call the operations in the order of this page.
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
    group[add_group]
    user[add_user]
    membership[add_membership]
    cv[add_controlled_vocabulary]
    datamodel[add_data_model]
    project --> legal
    project --> perms
    project --> group
    project --> cv
    project --> membership
    user --> membership
    group --> membership
    cv --> datamodel
    project --> datamodel
```

[`add_user`][dsp_vre._permissions.operations.add_user] needs no project.
[`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes the data models, their properties and classes
together.

## Example

The example creates a project with one item of each kind in the diagram.

```python
{% include "../../examples/set_up_project.py" %}
```

Each operation returns a [`Success`][dsp_vre._models.results.Success], a [`PartialSuccess`][dsp_vre._models.results.PartialSuccess]
or a [`Failure`][dsp_vre._models.results.Failure]. The `match` statement covers all cases.

## Items That Exist

An operation does not change an item that exists. The result lists it in `skipped`.
The section "Server Operations" of each domain page says when an item exists.

## Errors

Each operation validates its input first. A problem gives a [`Failure`][dsp_vre._models.results.Failure], and the
operation writes nothing.
An operation on a project that does not exist gives a [`Failure`][dsp_vre._models.results.Failure] with
[`NotFound`][dsp_vre._models.problem_types.NotFound].

An error of the server before the first write gives a [`Failure`][dsp_vre._models.results.Failure].
An error during the writes stops the operation. The result is a
[`PartialSuccess`][dsp_vre._models.results.PartialSuccess].
It holds the items of the complete steps and the problem of the server.
Call the operation with the same input to add the rest. The items that exist are skipped.

[`add_membership`][dsp_vre._permissions.operations.add_membership] writes the other memberships if a user or a group of
one membership is not on the server.
The problem of that membership is in `failed`.

[`add_data_model`][dsp_vre._data_model.operations.add_data_model] takes `dry_run=True`: it validates the input against
the server and writes nothing.

!!! attention

    If the server stops [`add_data_model`][dsp_vre._data_model.operations.add_data_model] during the classes, the
    classes that it created get no cardinalities
    on the next call.

## Not Supported Yet

The input can describe some features that the operations cannot write yet.
The validation reports them as [`NotSupportedYet`][dsp_vre._models.problem_types.NotSupportedYet], and the result is a
[`Failure`][dsp_vre._models.results.Failure]:

| Feature                                                                             | Context of the problem                                            |
| ----------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| [`ProjectRole.READ`][dsp_vre._permissions.models.users.ProjectRole] in a membership | [`MembershipContext`][dsp_vre._models.contexts.MembershipContext] |
| A cardinality with `visibility=PRIVATE`                                             | The class                                                         |
| `file_visibility=PRIVATE` on a class with a file                                    | The class                                                         |
