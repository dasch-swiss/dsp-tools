# Permissions

Users and memberships have no `Parsed*` model: `_create/users.py` builds the requests directly.

## Groups

```mermaid
---
title: Groups
---
stateDiagram-v2
    state "Group" as g_pub
    state "ParsedGroup" as g_parsed
    state "dict" as g_req
    state "GroupNameToIriLookup" as g_out
    g_pub --> g_parsed: groups
    g_parsed --> g_req: serialise_one_group
    g_req --> g_out: create_groups
```

## Users

```mermaid
---
title: Users
---
stateDiagram-v2
    state "User" as u_pub
    state "dict" as u_req
    state "user IRI" as u_out
    u_pub --> u_req: _user_dict
    u_req --> u_out: write_users
```

`write_users` skips a user whose username or email is on the server (`read_server_users`).
[`add_user`][dsp_vre._permissions.operations.add_user] calls it directly, without the workflow.

## Memberships

```mermaid
---
title: Memberships
---
stateDiagram-v2
    state "ProjectMembership" as m_pub
    state "MembershipTargets" as m_targets
    state "API calls" as m_req
    m_pub --> m_targets: user IRIs<br/>GroupNameToIriLookup
    m_targets --> m_req: write_memberships
```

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

[`add_data_model`][dsp_vre._data_model.operations.add_data_model] calls `create_overrules` for its new private items and
files.
[`set_permission_settings`][dsp_vre._permissions.operations.set_permission_settings] calls `read_group_doaps`, then
`replace_group_doaps`.
They delete the DOAPs of the groups `ProjectAdmin` and `ProjectMember`, and write one DOAP for `ProjectMember`.
The DOAPs of classes and properties stay.

| Public value                                                                                                                                 | Server value                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| [`Visibility`][dsp_vre._permissions.models.visibility.Visibility], [`FileVisibility`][dsp_vre._permissions.models.visibility.FileVisibility] | `ParsedPermissions`: overrules of private items, limited view, private file values |
