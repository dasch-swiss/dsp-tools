# Permissions

Users, custom groups and memberships control who can work in a project.
The permission settings and the visibility of classes and properties control who can see the data.
See the [example](workflows/set-up-project.md#example).

## Build the Input

### Users, Groups and Memberships

- A user is an account on the server. It does not belong to a project.
- A custom group belongs to a project.
- A membership makes a user a member of the project, with a `ProjectRole` and optional custom groups.
  The membership refers to the user by a `UserAccount` (username and email), and to the groups by name.
  `vre_permissions.user_account()` builds the `UserAccount`.

::: dsp_vre._permissions.users
    options:
        heading_level: 4

::: dsp_vre._permissions.groups
    options:
        heading_level: 4

::: dsp_vre._permissions.memberships
    options:
        heading_level: 4

### Visibility and Permission Settings

The default visibility is `Visibility.PUBLIC`. These items have a visibility:

- The project, in `vre_permissions.permission_settings(visibility=...)`.
- A class or a property, in its factory.
- The file of a class with a file, in `file_visibility`.
  `FileVisibility.LIMITED_VIEW` shows the file with a restriction, for example a smaller image.
  `restricted_view` in the permission settings sets the restriction:
  `restricted_percent`, `restricted_square` or `watermark`.

::: dsp_vre._permissions.project_permissions
    options:
        heading_level: 4

::: dsp_vre._permissions.restricted_view
    options:
        heading_level: 4

## Server Operations

- `add_user` creates users without a project. It validates each user alone.
  A user whose username or email is on the server exists. The result lists it in `skipped`.
- `add_group` creates custom groups in a project.
  A group whose name is in the project exists. The result lists it in `skipped`.
- `add_membership` makes users members of a project.
  A member gets the missing admin role and the missing groups. The result lists the membership in `updated`.
  It never removes a role or a group. A membership with no missing part is in `skipped`.
  The membership fails if a user on the server has the username or the email, but not both.
  Two memberships of one user in one call give a `Failure`.
- `set_permission_settings` replaces the default permissions of the groups `ProjectAdmin` and `ProjectMember`.
  It keeps the default permissions of the private classes and properties.
  It also sets `restricted_view`, if the settings have one.
- `allowed_operations` returns the operations that the user of the session can do in a project.
  See [Rights](working-with-dsp-vre/connect.md#rights).

`add_data_model` adds the default permissions of its new private items and of their files.

::: dsp_vre._permissions.operations

## Dataclasses

::: dsp_vre._permissions.models.users

::: dsp_vre._permissions.models.visibility

::: dsp_vre._permissions.models.project_permission_settings

::: dsp_vre._permissions.models.rights
