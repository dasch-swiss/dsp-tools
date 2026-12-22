# Connect

[`connect`][dsp_vre.vre_session.connect] logs in to a DSP server.
It returns a [`Result`](results.md#result). `expect()` gives the [`Session`][dsp_vre.vre_session.Session],
or raises an exception if the login failed.
Give the [`Session`][dsp_vre.vre_session.Session] to each operation.

If you do not want an exception, use `match` on the result:

- [`Success`][dsp_vre.vre_results.Success] holds the [`Session`][dsp_vre.vre_session.Session].
- [`Failure`][dsp_vre.vre_results.Failure] holds the problem. [`BadCredentials`][dsp_vre.vre_results.BadCredentials]
  means that the server did not accept the email and the password.
  [`Stopped`][dsp_vre.vre_results.Stopped] means that the server gave no answer, or an answer that is no login.

See the [example](../workflows/set-up-project.md#example).

## Rights

The rights depend on the operation:

| Operation                                                                                    | Right         |
| -------------------------------------------------------------------------------------------- | ------------- |
| [`create_project`][dsp_vre.vre_project.create_project]                                       | System admin  |
| [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project]                       | System admin  |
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

If the project exists, [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] needs no right.

A system admin can do all operations. A project admin can do the operations with "Project admin" in the table.
Other users can do none.

[`allowed_operations`][dsp_vre.vre_permissions.allowed_operations] in `vre_permissions` returns the operations
that the user can do in a project, as in the table.

## Server Operations

::: dsp_vre.vre_session.connect

## Dataclasses

::: dsp_vre.vre_session.Session
