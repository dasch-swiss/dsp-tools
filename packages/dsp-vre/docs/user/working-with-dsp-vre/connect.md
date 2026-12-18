# Connect

`connect` logs in to a DSP server and returns a `Connected` object, which holds the `Session`.
Give the `Session` to each operation.
Bad credentials and an unreachable server give a `Failure`. See the [example](../workflows/set-up-project.md#example).

## Rights

The rights depend on the operation:

| Operation                                                                   | Right         |
| --------------------------------------------------------------------------- | ------------- |
| `create_project`                                                            | System admin  |
| `add_user`, `add_membership`                                                | System admin  |
| `set_legal_settings`, `set_permission_settings`, `add_group`                | Project admin |
| `add_controlled_vocabulary`, `add_data_model`                               | Project admin |

`add_user` and `add_membership` read all users of the server, to find the users that exist.
The server gives the usernames and emails of other users only to a system admin.

A system admin can do all operations. A project admin can do the operations with "Project admin" in the table.
Other users can do none.

`allowed_operations(session, shortcode=...)` in `vre_permissions` returns the operations that the
user can do in a project, as in the table.
If the project does not exist, it gives a system admin only the operations that need no project:
`CREATE_PROJECT` and `ADD_USER`.

## Server Operations

::: dsp_vre._session

## Dataclasses

::: dsp_vre._models.session
