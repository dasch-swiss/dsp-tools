# Connect

`connect` logs in to a DSP server and returns a `Connected` object, which holds the `Session`.
Give the `Session` to each operation.
Bad credentials and an unreachable server give a `Failure`. See the [example](../workflows/set-up-project.md#example).

## Rights

The rights depend on the operation:

| Operation                                                        | Right        |
| ---------------------------------------------------------------- | ------------ |
| `set_up_project`, `add_to_project`, `add_user`, `add_membership` | System admin |

These operations read all users of the server, to find the users that exist.
Only a system admin can read them.

!!! note "Planned"

    `allowed_operations(session, shortcode=...)` in `dsp_vre.permissions.rights` returns the operations that the
    user can do in a project. It is not implemented yet.

## Reference

::: dsp_vre.session

::: dsp_vre.models.session
