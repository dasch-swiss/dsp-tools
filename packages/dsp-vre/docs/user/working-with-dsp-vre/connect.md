# Connect

[`connect`][dsp_vre._session.connect] logs in to a DSP server.
It returns a [`Connected`][dsp_vre._models.session.Connected] object,
which holds the [`Session`][dsp_vre._models.session.Session].
Give the [`Session`][dsp_vre._models.session.Session] to each operation.
Bad credentials and an unreachable server give a [`Failure`][dsp_vre._models.results.Failure].
See the [example](../workflows/set-up-project.md#example).

## Rights

The rights depend on the operation:

| Operation                                                                                            | Right         |
| ---------------------------------------------------------------------------------------------------- | ------------- |
| [`create_project`][dsp_vre._project.operations.create_project]                                       | System admin  |
| [`add_user`][dsp_vre._permissions.operations.add_user]                                               | System admin  |
| [`add_membership`][dsp_vre._permissions.operations.add_membership]                                   | System admin  |
| [`set_legal_settings`][dsp_vre._project.operations.set_legal_settings]                               | Project admin |
| [`set_permission_settings`][dsp_vre._permissions.operations.set_permission_settings]                 | Project admin |
| [`add_group`][dsp_vre._permissions.operations.add_group]                                             | Project admin |
| [`add_controlled_vocabulary`][dsp_vre._controlled_vocabularies.operations.add_controlled_vocabulary] | Project admin |
| [`add_data_model`][dsp_vre._data_model.operations.add_data_model]                                    | Project admin |

[`add_user`][dsp_vre._permissions.operations.add_user] and
[`add_membership`][dsp_vre._permissions.operations.add_membership] read all users of the server, to find the users that
exist.
The server gives the usernames and emails of other users only to a system admin.

A system admin can do all operations. A project admin can do the operations with "Project admin" in the table.
Other users can do none.

[`allowed_operations`][dsp_vre._permissions.operations.allowed_operations] in `vre_permissions` returns the operations
that the user can do in a project, as in the table.
If the project does not exist, it gives a system admin only the operations that need no project:
`CREATE_PROJECT` and `ADD_USER`.

## Server Operations

::: dsp_vre._session

## Dataclasses

::: dsp_vre._models.session
