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
    cv[create_or_skip_controlled_vocabularies]
    validate[validate_data_model]
    datamodel[create_or_skip_data_model]
    project -.-> legal
    project --> perms
    project --> group
    project --> cv
    project --> membership
    user --> membership
    group --> membership
    cv --> validate
    project --> validate
    validate -.-> datamodel
    cv --> datamodel
    project --> datamodel
```

[`create_project`][dsp_vre.vre_project.create_project] also takes the legal settings.
Thus its dashed arrow is optional: call [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] to change them
later.
[`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] needs no project.
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] writes the data models, their
properties and classes together.
[`validate_data_model`][dsp_vre.vre_data_model.validate_data_model] is optional: it does the checks of
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model], but writes nothing.

## Validate First

Use [`validate_data_model`][dsp_vre.vre_data_model.validate_data_model] at one of these times:

- After the controlled vocabularies, directly before the data model. Then each check has all the items that it needs.
- Before a change of a project that exists, for example a new class. The preview tells what the change writes.

Before the project exists, the function cannot check the input: the problem is
[`NotFound`][dsp_vre.vre_results.NotFound].
The other operations have no function that validates. They check their own input before the first write.

## Example

The example creates a project with one item of each kind in the diagram.

```python
{% include "../../examples/set_up_project.py" %}
```

Each operation returns a [`Result`][dsp_vre.vre_results.Result]. `expect()` raises an exception for a problem.

## Items That Exist

If the project exists, [`create_project`][dsp_vre.vre_project.create_project] in the example raises an exception.
To run the script again, use [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project].
It does not change the legal settings of a project that exists.
The page [Project](../project.md#server-operations) shows the difference.

The operations with `or_skip` or `or_ensure` in their name accept an item that exists. Its entry in the report is
[`Existing`][dsp_vre.vre_results.Existing].
They do not change what exists, but they add the missing parts of an item, for example a cardinality of a class.
The section "Server Operations" of each domain page says when an item exists.

## Errors

Each operation validates its input first. If the input has a problem, the operation writes nothing.

The rules of a [`Result`][dsp_vre.vre_results.Result] and its report are on the page
[Results](../working-with-dsp-vre/results.md#result).
Solve the problem, then call the operation with the same input to add the rest.
If the run created the project, but not all legal settings, call
[`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] in place of it.

## Not Supported Yet

The input can describe some features that the operations cannot write yet.
The validation reports them as [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet], and the operation writes
nothing:

| Feature                                                                   | Context of the problem                                       |
| ------------------------------------------------------------------------- | ------------------------------------------------------------ |
| [`ProjectRole.READ`][dsp_vre.vre_permissions.ProjectRole] in a membership | [`MembershipContext`][dsp_vre.vre_results.MembershipContext] |
| A cardinality with `visibility=PRIVATE`                                   | The class                                                    |
| `file_visibility=PRIVATE` on a class with a file                          | The class                                                    |
