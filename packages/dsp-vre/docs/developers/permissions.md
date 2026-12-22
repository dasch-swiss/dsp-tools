# Permissions

The operations are in `_permissions/operations.py`. The primitives of the users, the groups and the memberships are in
the package `_permissions/primitives/`.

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
    g_pub --> g_parsed: groups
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

## Default Permissions

```mermaid
---
title: Default permissions
---
stateDiagram-v2
    state "written classes and properties" as pe_pub
    state "ParsedPermissions" as pe_parsed
    state "dict for each DOAP" as pe_req
    pe_pub --> pe_parsed: overrules
    pe_parsed --> pe_req: create_overrules
```

[`add_data_model`][dsp_vre.vre_data_model.add_data_model] calls `create_overrules` for its new private items and
files.
[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] calls `read_group_doaps`, then
`replace_group_doaps`.
They delete the DOAPs of the groups `ProjectAdmin` and `ProjectMember`, and write one DOAP for `ProjectMember`.
The DOAPs of classes and properties stay.

| Public value                                                                                                   | Server value                                                                       |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| [`Visibility`][dsp_vre.vre_permissions.Visibility], [`FileVisibility`][dsp_vre.vre_permissions.FileVisibility] | `ParsedPermissions`: overrules of private items, limited view, private file values |
