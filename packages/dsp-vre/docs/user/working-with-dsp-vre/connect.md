# Connect

[`connect`][dsp_vre.vre_session.connect] logs in to a DSP server.
It returns a [`Connected`][dsp_vre.vre_session.Connected] object,
which holds the [`Session`][dsp_vre.vre_session.Session].
Give the [`Session`][dsp_vre.vre_session.Session] to each operation.
Bad credentials and an unreachable server give a [`Failure`][dsp_vre.vre_results.Failure].
See the [example](../workflows/set-up-project.md#example).

## Rights

The rights depend on the operation:

| Operation                                                                                    | Right         |
| -------------------------------------------------------------------------------------------- | ------------- |
| [`create_project`][dsp_vre.vre_project.create_project]                                       | System admin  |
| [`add_user`][dsp_vre.vre_permissions.add_user]                                               | System admin  |
| [`add_membership`][dsp_vre.vre_permissions.add_membership]                                   | System admin  |
| [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]                               | Project admin |
| [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]                 | Project admin |
| [`add_group`][dsp_vre.vre_permissions.add_group]                                             | Project admin |
| [`add_controlled_vocabulary`][dsp_vre.vre_controlled_vocabularies.add_controlled_vocabulary] | Project admin |
| [`add_data_model`][dsp_vre.vre_data_model.add_data_model]                                    | Project admin |

[`add_user`][dsp_vre.vre_permissions.add_user] and
[`add_membership`][dsp_vre.vre_permissions.add_membership] read all users of the server, to find the users that
exist.
The server gives the usernames and emails of other users only to a system admin.

A system admin can do all operations. A project admin can do the operations with "Project admin" in the table.
Other users can do none.

[`allowed_operations`][dsp_vre.vre_permissions.allowed_operations] in `vre_permissions` returns the operations
that the user can do in a project, as in the table.
If the project does not exist, it gives a system admin only the operations that need no project:
`CREATE_PROJECT` and `ADD_USER`.

## Server Operations

::: dsp_vre.vre_session.connect

## Dataclasses

::: dsp_vre.vre_session.Session

::: dsp_vre.vre_session.Connected
