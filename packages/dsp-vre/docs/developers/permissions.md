# Permissions

The operations are in `_permissions/operations.py`. The primitives are in the package `_permissions/primitives/`.

## Users

[`create_users`][dsp_vre.vre_permissions.create_users],
[`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users] and
[`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] share one plan, `_run_users`: one
step for each user, and no step needs another one. They differ only in what they do with
[`AlreadyExists`][dsp_vre.vre_results.AlreadyExists] of the primitive `create_user`:

| Operation                                                                  | A user that exists                                                          |
| -------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| [`create_users`][dsp_vre.vre_permissions.create_users]                     | The result of the primitive.                                                |
| [`create_or_skip_users`][dsp_vre.vre_permissions.create_or_skip_users]     | `skip_existing`.                                                            |
| [`create_or_ensure_users`][dsp_vre.vre_permissions.create_or_ensure_users] | `treat_existing` with `read_user`, which checks the username and the email. |

`create_user` builds the request directly. The payload holds the password. `log_request` masks each password.

`read_user` finds one user by the username and the email:

```mermaid
---
title: The identity of a user
---
flowchart TD
    username[Read the user by the username]
    same[UserHandle]
    email[Read the user by the email]
    none[NotFound]
    mismatch[UserMismatch]
    username -->|has the email| same
    username -->|no user, or another email| email
    email -->|the same IRI| same
    email -->|no user in both reads| none
    email -->|each other case| mismatch
```

DSP-API shows the username and the email of a user only to a system admin and to the user.
For each other caller both fields are empty, thus only the comparison of the two IRIs finds the same user.

## Groups

[`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups] reads the project, then has one step for each
group.

```mermaid
---
title: Groups
---
stateDiagram-v2
    state "Group" as g_pub
    state "ParsedGroup" as g_parsed
    state "dict" as g_req
    g_pub --> g_parsed: parsed_group
    g_parsed --> g_req: serialise_one_group
```

DSP-API accepts the name of a group only one time on the server.
If a group of another project has the name, the problem is [`Rejected`][dsp_vre.vre_results.Rejected].
DSP-API has no request that finds a group by its name. Thus `read_groups` reads the groups of all projects.

## Memberships

[`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships] reads the project, and the groups if a
membership has groups. This is the plan of one
membership:

```mermaid
---
title: Plan of a membership
---
flowchart LR
    member[read_user<br/>add_project_member]
    admin[add_project_admin<br/>only for the role ADMIN]
    group[add_group_member<br/>for each group]
    member --> admin
    member --> group
```

An arrow goes from a step to a step that needs it.
The first step keeps the `UserHandle` as a known value for the other steps.

DSP-API accepts a member of a group that is not a member of the project. Thus the needs of the group step protect the
project: a user with the wrong email gets no part of the membership.

DSP-API refuses a change of a built-in user before it checks the right of the caller.
The problem is then [`Rejected`][dsp_vre.vre_results.Rejected], also for a caller without the right.

## Permission Settings

[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] reads the visibility of the
project, then has one step for each write:

```mermaid
---
title: Plan of the permission settings
---
flowchart LR
    visibility[set_project_visibility<br/>only if the input has a visibility]
    admin[remove_admin_visibility<br/>only if the project also has an admin visibility]
    view[set_restricted_view<br/>only if the input has a restricted view]
    visibility --> admin
```

An arrow goes from a step to a step that needs it.

A visibility is a DOAP on the server. The server copies it into each resource and value at their creation. It uses the
first one of this list that exists:

1. The DOAP of the group `ProjectAdmin`, if a project admin or a system admin creates the data.
2. The DOAP of the class or the property.
3. The DOAP of a custom group of the user who creates the data. `dsp-vre` writes none.
4. The DOAP of the group `ProjectMember`.

DSP-API gives a new project a DOAP for both groups.
[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] replaces the one of `ProjectMember` and
deletes the one of `ProjectAdmin`, if the input has a visibility. Thus the data of an admin also follows the visibility.
The delete needs the replacement: without the DOAP of `ProjectAdmin`, the data of an admin has the
visibility of the project, which is still public if the replacement failed.

The primitive replaces the DOAP in one request. Thus the project is never without a visibility.

As of December 2026, these rights apply in DSP-API: a project admin can create a DOAP and read the DOAPs of the project,
but only a system admin can replace or delete one. A project admin can set the restricted view.

| Public value                                               | Permissions in the DOAP                             |
| ---------------------------------------------------------- | --------------------------------------------------- |
| [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] | `CR` for `ProjectAdmin`, `D` for `ProjectMember`    |
| [`Visibility.PUBLIC`][dsp_vre.vre_permissions.Visibility]  | The same, and `V` for `KnownUser` and `UnknownUser` |

## Rights

[`allowed_operations`][dsp_vre.vre_permissions.allowed_operations] reads the groups of the user of the session
(`read_user_rights`) and the IRI of the project. The server has no request for the rights of an operation.
Thus the operation holds the right of each [`Operation`][dsp_vre.vre_permissions.Operation], and the e2e test in
dsp-tools checks them with a project admin and a system admin.

## Visibility of Classes and Properties

A visibility of a class, a property or the files of a class is a DOAP of its own.
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] writes it, with the primitive
`add_visibility` in `_data_model/primitives/visibilities.py`. It only creates DOAPs.
`_permissions/grants.py` holds the permissions of each visibility, for the project and for the data model:

| Public value                                                            | Permissions in the DOAP                                  |
| ----------------------------------------------------------------------- | -------------------------------------------------------- |
| [`Visibility`][dsp_vre.vre_permissions.Visibility]                      | The table in [Permission Settings](#permission-settings) |
| [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] | `PRIVATE`, and `RV` for `KnownUser` and `UnknownUser`    |

The DOAP of a file has the class and the file value property of its type, for example `hasStillImageFileValue`.
If a class is private, its files also get a private DOAP.
