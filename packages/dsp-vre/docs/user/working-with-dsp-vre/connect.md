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
Only a system admin can read them.

`allowed_operations(session, shortcode=...)` in `dsp_vre.permissions.operations` returns the operations that the
user can do in a project.

!!! warning "Known mismatch"

    `allowed_operations` follows the rights of the server, not the read of all users:

    - It returns `ADD_USER` for each user.
    - It returns `ADD_MEMBERSHIP` for a project admin.

    But `add_user` and `add_membership` need a system admin.
    For any other user, they return a `Failure` because the read of all users fails.

## Reference

::: dsp_vre.session

::: dsp_vre.models.session
