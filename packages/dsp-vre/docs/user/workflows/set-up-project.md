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

`add_user` needs no project. `add_data_model` writes the data models, their properties and classes together.

## Example

The example creates a project with one item of each kind in the diagram.

```python
{% include "../../examples/set_up_project.py" %}
```

Each operation returns `Success | PartialSuccess | Failure`. The `match` statement covers all cases.

## Items That Exist

An operation does not change an item that exists. The result lists it in `skipped`:

| Operation                   | An item exists if                                                                |
| --------------------------- | -------------------------------------------------------------------------------- |
| `create_project`            | Not skipped: the result is a `Failure` with `AlreadyExists`.                     |
| `set_legal_settings`        | The server has a value for the setting, or the license is enabled.               |
| `set_permission_settings`   | Not skipped: it replaces the default permissions of the groups.                  |
| `add_controlled_vocabulary` | Its name is in the project. Its nodes are not compared.                          |
| `add_group`                 | Its name is in the project.                                                      |
| `add_user`                  | Its username or its email is on the server.                                      |
| `add_membership`            | The user is a member with the role and all the groups. Else see below.           |
| `add_data_model`            | Its name is in the project. A class that exists gets no cardinalities.           |

`add_membership` adds the missing admin role and the missing groups to a member of the project.
The result lists the membership in `updated`. It never removes a role or a group.

## Errors

Each operation validates its input first. A problem gives a `Failure`, and the operation writes nothing.
An operation on a project that does not exist gives a `Failure` with `NotFound`.

An error of the server before the first write gives a `Failure`.
An error during the writes stops the operation. The result is a `PartialSuccess`.
It holds the items of the complete steps and the problem of the server.
Call the operation with the same input to add the rest. The items that exist are skipped.

`add_membership` writes the other memberships if a user or a group of one membership is not on the server.
The problem of that membership is in `failed`.

`add_data_model` takes `dry_run=True`: it validates the input against the server and writes nothing.

!!! note

    If the server stops `add_data_model` during the classes, the classes that it created get no cardinalities
    on the next call.

## Not Supported Yet

The input can describe some features that the operations cannot write yet.
The validation reports them as `NotSupportedYet`, and the result is a `Failure`:

| Feature                                          | Context of the problem |
| ------------------------------------------------ | ---------------------- |
| `ProjectRole.READ` in a membership               | `MembershipContext`    |
| A cardinality with `visibility=PRIVATE`          | The class              |
| `file_visibility=PRIVATE` on a class with a file | The class              |
