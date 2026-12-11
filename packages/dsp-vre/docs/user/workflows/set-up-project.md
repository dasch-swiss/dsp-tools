# Set Up a Project

`dsp_vre.set_up` has two operations that write many items in one run:

- `set_up_project` creates a new project and all its items.
- `add_to_project` adds items to a project that exists.

Both operations take the items as keyword arguments. Each argument has the default `()`.
The domain pages describe the items:
[Project](../project.md), [Permissions](../permissions.md), [Data model](../data-model.md) and
[Controlled vocabularies](../controlled-vocabularies.md).

## Dependencies of the Items

An item can refer to other items. An arrow goes from an item to an item that refers to it.
The input or the server must hold each item that an item refers to.

```mermaid
flowchart LR
    project[Project]
    group[Group]
    user[User]
    membership[Membership]
    cv[Controlled vocabulary]
    datamodel[Data model]
    property[Property]
    resourceclass[Class]
    project --> group
    project --> membership
    user --> membership
    group --> membership
    project --> cv
    project --> datamodel
    datamodel --> property
    cv --> property
    datamodel --> resourceclass
    property -- cardinality --> resourceclass
```

## Example

The example creates a project with one item of each kind in the diagram.

```python
{% include "../../examples/set_up_project.py" %}
```

The `match` statements cover all cases: `connect` returns `Connected | Failure`, and `set_up_project` returns
`Success | PartialSuccess | Failure`.

## Differences of the Two Operations

| Situation                    | `set_up_project`               | `add_to_project`                         |
| ---------------------------- | ------------------------------ | ---------------------------------------- |
| The project exists           | `Failure` with `AlreadyExists` | Adds the items                           |
| The project does not exist   | Creates the project            | `Failure` with `NotFound`                |
| An item exists on the server | Skipped                        | Skipped                                  |
| Default permissions          | Creates them                   | Adds only the overrules of the new items |

## The Run

A run has these steps:

1. Read the project from the server: the project, its data models, controlled vocabularies, groups and members,
   and all users of the server.
2. Validate the complete input together with the items on the server.
   If there is a problem, the result is a `Failure` and the run writes nothing.
3. If `dry_run=True`, stop here. The result is an empty `Success`.
4. Write the items in this order: project, controlled vocabularies, groups, users, memberships, data models, classes,
   properties, cardinalities, permissions.

The order of the steps is `ProgressStep`. See [Progress](../working-with-dsp-vre/progress.md).

## Items That Exist

The run does not change an item that exists. The result lists it in `skipped`:

- A user exists if its username or its email is on the server.
- A membership exists if the user is a member of the project.
- A data model that exists is skipped. Its new classes and properties are added.
- A class that exists gets no cardinalities.

## Errors of the Server

An error of the server before the first write gives a `Failure`.
An error during the writes stops the run. The result is a `PartialSuccess`.
It holds the items of the complete steps and the problem of the server.
Call `add_to_project` with the same input to add the rest.
The items that exist are skipped.

!!! note

    If the server stops the run during the classes, the classes that it created get no cardinalities on the next run.

## Not Supported Yet

The input can describe some features that the run cannot write yet.
The validation reports them as `NotSupportedYet`, and the result is a `Failure`:

| Feature                                          | Context of the problem      |
| ------------------------------------------------ | --------------------------- |
| `ProjectRole.READ` in a membership               | `MembershipContext`         |
| `restricted_view` in the permission settings     | `PermissionSettingsContext` |
| A cardinality with `visibility=PRIVATE`          | The class                   |
| `file_visibility=PRIVATE` on a class with a file | The class                   |

## Reference

::: dsp_vre.set_up
