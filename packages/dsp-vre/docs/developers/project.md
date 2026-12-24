# Project

The operations are in `_project/operations.py`, the primitives in `_project/primitives.py`.

## Create a Project

[`create_project`][dsp_vre.vre_project.create_project] and
[`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] share one plan, `_run_create_project`.
They differ in two points:

- What a project that exists is. The strict operation passes the result of the primitive on.
  The other one maps it with `skip_existing`.
- The moment of the first write. [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] sends the
  request that creates the project before it makes the plan. The step of the project then only reports the outcome.
  If the project exists, the plan has no step for the legal settings.
  A read before the plan cannot decide this, because another client can create the project after the read.

A new project has no settings to keep and no license to disable. Thus neither operation reads the server first.

```mermaid
---
title: Plan of a new project with all legal settings
---
flowchart LR
    project[create_project]
    enable[enable_media_license<br/>for each license of the input]
    holder[allow_copyright_holder]
    data[set_data_legal_settings]
    project --> enable
    project --> holder
    project --> data
    enable -->|only the data license| data
    holder --> data
```

An arrow goes from a step to a step that needs it. Each box is one primitive.

The request that creates the project holds the licenses of the input. Without them, the server enables the licenses that
it recommends. The steps `enable_media_license` change nothing on a new project.
The plan holds them, so that the report has an entry for each license.

The conversions of the project:

```mermaid
---
title: Project
---
stateDiagram-v2
    state "Project" as p_pub
    state "ParsedProjectMetadata" as p_parsed
    state "dict" as p_req
    p_pub --> p_parsed: project_metadata
    p_parsed --> p_req: serialise_project
```

## Legal Settings

[`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] has the same plan without the project.
After it enabled all licenses of the input, it also disables each other license (`disable_media_license`).
It sends a [`License`][dsp_vre.vre_project.License] as `http://rdfh.ch/licenses/<slug>` (`license_iri`).

The operation reads the settings of the server before the plan, for two reasons:

- The server replaces all settings of the data in one request. Thus the request repeats the values that the input omits.
- The server has no request that replaces the list of the enabled licenses. Thus the plan needs the licenses to disable.

The read keeps the IRIs of the licenses (`LegalSettingsOnServer`).
A data license that [`License`][dsp_vre.vre_project.License] does not know then stays on the server.
An enabled license that [`License`][dsp_vre.vre_project.License] does not know is an
[`UnsupportedDataError`][dsp_vre.vre_results.UnsupportedDataError], if the input replaces the licenses.

As of December 2026, DSP-API has these limits:

- It cannot remove an allowed copyright holder. Only a system admin can replace one by another.
- It does not check that the data copyright holder is an allowed one.
- It does not tell if a write changed a value. Thus each entry is [`Written`][dsp_vre.vre_results.Written].
