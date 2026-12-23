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

| Operation                                                                                                              | Right                        |
| ---------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [`create_project`][dsp_vre.vre_project.create_project]                                                                 | System admin                 |
| [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project]                                                 | System admin                 |
| [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]                                           | System admin                 |
| [`create_users`][dsp_vre.vre_permissions.create_users]                                                                 | Project admin of any project |
| [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users]                                                 | Project admin of any project |
| [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users]                                             | Project admin of any project |
| [`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships]                                           | Project admin                |
| [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]                                                         | Project admin                |
| [`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups]                                               | Project admin                |
| [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies] | Project admin                |
| [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model]                                        | Project admin                |
| [`validate_data_model`][dsp_vre.vre_data_model.validate_data_model]                                                    | None                         |

If the project exists, [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] needs no right.
If the input has only a restricted view,
[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] needs only a project admin.

A system admin can do all operations. A project admin can do the operations with "Project admin" in the table.
Other users can do only the operation with "None" in the table. But if all items of the input exist, these operations
write nothing, thus they need no right: [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users],
[`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users],
[`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups],
[`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies]
and [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model].
But [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] cannot find the visibility of a
private item without the right. It then tries to write the visibility, and the problem is
[`MissingRight`][dsp_vre.vre_results.MissingRight].

[`allowed_operations`][dsp_vre.vre_permissions.allowed_operations] in `vre_permissions` returns the operations
that the user can do in a project. It also needs no right. For a set of variants, for example the operations for users,
it returns one [`Operation`][dsp_vre.vre_permissions.Operation].

## Server Operations

::: dsp_vre.vre_session.connect

## Dataclasses

::: dsp_vre.vre_session.Session
