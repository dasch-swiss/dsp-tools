# Permissions

Users, custom groups and memberships control who can work in a project.
The permission settings and the visibility of classes and properties control who can see the data.
See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Users, Groups and Memberships

- A user is an account on the server. It does not belong to a project.
- A custom group belongs to a project. Its name is unique on the server.
- A membership makes a user a member of the project, with a
  [`ProjectRole`][dsp_vre.vre_permissions.ProjectRole] and optional custom groups.
  The membership refers to the user by a [`UserAccount`][dsp_vre.vre_permissions.UserAccount] (username and
  email), and to the groups by name.
  [`vre_permissions.user_account()`][dsp_vre.vre_permissions.user_account] builds the
  [`UserAccount`][dsp_vre.vre_permissions.UserAccount].

::: dsp_vre.vre_permissions.user_account

::: dsp_vre.vre_permissions.user

::: dsp_vre.vre_permissions.group

::: dsp_vre.vre_permissions.membership

### Visibility and Permission Settings

These items have a visibility:

- The project, in
  [`vre_permissions.permission_settings(visibility=...)`][dsp_vre.vre_permissions.permission_settings].
  If you omit it, the project keeps its visibility.
- A class or a property, in its factory.
- The file of a class with a file, in `file_visibility`.
  [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] shows the file with a
  restriction, for example a smaller image.
  `restricted_view` in the permission settings sets the restriction:
  [`restricted_percent`][dsp_vre.vre_permissions.restricted_percent],
  [`restricted_square`][dsp_vre.vre_permissions.restricted_square] or
  [`watermark`][dsp_vre.vre_permissions.watermark].

The default of a class, a property and a file is public.

::: dsp_vre.vre_permissions.permission_settings

::: dsp_vre.vre_permissions.restricted_percent

::: dsp_vre.vre_permissions.restricted_square

::: dsp_vre.vre_permissions.watermark

## Server Operations

### Users That Can Exist

The operations for users differ in what they do if a user on the server has the username or the email:

| Operation                                                                  | The user exists                                                                                                                                                                  |
| -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`create_users`][dsp_vre.vre_permissions.create_users]                     | The problem [`AlreadyExists`][dsp_vre.vre_results.AlreadyExists].                                                                                                                |
| [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users]     | The success [`Existing`][dsp_vre.vre_results.Existing]. It does not compare the user with the input.                                                                             |
| [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] | The success [`Existing`][dsp_vre.vre_results.Existing] if the username and the email belong to one user. If not, the problem [`UserMismatch`][dsp_vre.vre_results.UserMismatch]. |

A frequent task is to add users to a project, and to create the ones that are not on the server:

```python
{% include "../examples/add_users_to_project.py" %}
```

!!! attention

    A common username, for example `jsmith`, can belong to another person on the server.
    [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users] does not find this case: the entry of the
    user is [`Existing`][dsp_vre.vre_results.Existing].
    [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] finds it, and
    [`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships] also checks the username and the email.
    Thus the other person does not become a member of the project.

::: dsp_vre.vre_permissions.create_users

::: dsp_vre.vre_permissions.create_or_skip_users

::: dsp_vre.vre_permissions.create_or_ensure_users

### Groups and Memberships in a Project

::: dsp_vre.vre_permissions.create_or_skip_groups

::: dsp_vre.vre_permissions.add_or_skip_memberships

### Permission Settings and Rights

::: dsp_vre.vre_permissions.set_permission_settings

::: dsp_vre.vre_permissions.allowed_operations

## Dataclasses

::: dsp_vre.vre_permissions.User

::: dsp_vre.vre_permissions.UserAccount

::: dsp_vre.vre_permissions.Group

::: dsp_vre.vre_permissions.ProjectRole

::: dsp_vre.vre_permissions.ProjectMembership

::: dsp_vre.vre_permissions.Visibility

::: dsp_vre.vre_permissions.FileVisibility

::: dsp_vre.vre_permissions.RestrictedPercent

::: dsp_vre.vre_permissions.RestrictedSquare

::: dsp_vre.vre_permissions.Watermark

::: dsp_vre.vre_permissions.RestrictedView

::: dsp_vre.vre_permissions.ProjectPermissionSettings

::: dsp_vre.vre_permissions.Operation

::: dsp_vre.vre_permissions.UserProblem

::: dsp_vre.vre_permissions.GroupProblem

::: dsp_vre.vre_permissions.MembershipProblem

::: dsp_vre.vre_permissions.PermissionSettingsProblem
