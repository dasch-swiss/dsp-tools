# Permissions

Users, custom groups and memberships control who can work in a project.
The permission settings and the visibility of classes and properties control who can see the data.
See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Users, Groups and Memberships

- A user is an account on the server. It does not belong to a project.
- A custom group belongs to a project.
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

The default visibility is [`Visibility.PUBLIC`][dsp_vre.vre_permissions.Visibility]. These items have a
visibility:

- The project, in
  [`vre_permissions.permission_settings(visibility=...)`][dsp_vre.vre_permissions.permission_settings].
- A class or a property, in its factory.
- The file of a class with a file, in `file_visibility`.
  [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] shows the file with a
  restriction, for example a smaller image.
  `restricted_view` in the permission settings sets the restriction:
  [`restricted_percent`][dsp_vre.vre_permissions.restricted_percent],
  [`restricted_square`][dsp_vre.vre_permissions.restricted_square] or
  [`watermark`][dsp_vre.vre_permissions.watermark].

::: dsp_vre.vre_permissions.permission_settings

::: dsp_vre.vre_permissions.restricted_percent

::: dsp_vre.vre_permissions.restricted_square

::: dsp_vre.vre_permissions.watermark

## Server Operations

::: dsp_vre.vre_permissions.add_user

::: dsp_vre.vre_permissions.add_group

::: dsp_vre.vre_permissions.add_membership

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
