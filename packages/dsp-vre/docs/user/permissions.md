# Permissions

Users, custom groups and memberships control who can work in a project.
The permission settings and the visibility of classes and properties control who can see the data.
See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Users, Groups and Memberships

- A user is an account on the server. It does not belong to a project.
- A custom group belongs to a project.
- A membership makes a user a member of the project, with a
  [`ProjectRole`][dsp_vre._permissions.models.users.ProjectRole] and optional custom groups.
  The membership refers to the user by a [`UserAccount`][dsp_vre._permissions.models.users.UserAccount] (username and
  email), and to the groups by name.
  [`vre_permissions.user_account()`][dsp_vre._permissions.users.user_account] builds the
  [`UserAccount`][dsp_vre._permissions.models.users.UserAccount].

::: dsp_vre._permissions.users

::: dsp_vre._permissions.groups

::: dsp_vre._permissions.memberships

### Visibility and Permission Settings

The default visibility is [`Visibility.PUBLIC`][dsp_vre._permissions.models.visibility.Visibility]. These items have a
visibility:

- The project, in
  [`vre_permissions.permission_settings(visibility=...)`][dsp_vre._permissions.project_permissions.permission_settings].
- A class or a property, in its factory.
- The file of a class with a file, in `file_visibility`.
  [`FileVisibility.LIMITED_VIEW`][dsp_vre._permissions.models.visibility.FileVisibility] shows the file with a
  restriction, for example a smaller image.
  `restricted_view` in the permission settings sets the restriction:
  [`restricted_percent`][dsp_vre._permissions.restricted_view.restricted_percent],
  [`restricted_square`][dsp_vre._permissions.restricted_view.restricted_square] or
  [`watermark`][dsp_vre._permissions.restricted_view.watermark].

::: dsp_vre._permissions.project_permissions

::: dsp_vre._permissions.restricted_view

## Server Operations

::: dsp_vre._permissions.operations

## Dataclasses

::: dsp_vre._permissions.models.users

::: dsp_vre._permissions.models.visibility

::: dsp_vre._permissions.models.project_permission_settings

::: dsp_vre._permissions.models.rights
