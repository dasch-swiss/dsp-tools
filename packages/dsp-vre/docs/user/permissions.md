# Permissions

Users, custom groups and memberships control who can work in a project.
The permission settings and the visibility of classes and properties control who can see the data.
See the [example](workflows/set-up-project.md#example).

## Users, Groups and Memberships

- A user is an account on the server. It does not belong to a project.
- A custom group belongs to a project.
- A membership makes a user a member of the project, with a `ProjectRole` and optional custom groups.
  The membership refers to the user by a `UserAccount` (username and email), and to the groups by name.
  `users.user_account()` builds the `UserAccount`.
  The membership fails if a user on the server has the username or the email, but not both.
  The validation finds this before anything is written to the server.

`add_user` creates users without a project. It validates each user alone.
`add_membership` makes users members of a project. A member gets the missing admin role and groups.

## Visibility

The default visibility is `Visibility.PUBLIC`. These items have a visibility:

- The project, in `project_permissions.settings(visibility=...)`.
- A class or a property, in its factory.
- The file of a class with a file, in `file_visibility`.
  `FileVisibility.LIMITED_VIEW` shows the file with a restriction, for example a smaller image.

`project_permissions.set_permission_settings` replaces the default permissions of the groups of the project.
It keeps the default permissions of the private classes and properties.
It also sets `restricted_view`, if the settings have one.
`add_data_model` adds the default permissions of its new private items and of their files.

`rights.allowed_operations` returns the operations that the user of the session can do in a project.

## Reference

::: dsp_vre.permissions.users

::: dsp_vre.permissions.groups

::: dsp_vre.permissions.memberships

::: dsp_vre.permissions.project_permissions

::: dsp_vre.permissions.restricted_view

### Dataclasses

::: dsp_vre.permissions.models.users
    options:
        heading_level: 4

::: dsp_vre.permissions.models.visibility
    options:
        heading_level: 4

::: dsp_vre.permissions.models.project_permission_settings
    options:
        heading_level: 4
