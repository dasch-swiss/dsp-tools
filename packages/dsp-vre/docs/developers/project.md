# Project

[`create_project`][dsp_vre.vre_project.create_project] writes only the project. The other operations read the
project IRI from the server.

```mermaid
---
title: Project
---
stateDiagram-v2
    state "Project" as p_pub
    state "ParsedProjectMetadata" as p_parsed
    state "dict" as p_req
    state "project IRI" as p_out
    p_pub --> p_parsed: project_metadata
    p_parsed --> p_req: serialise_project
    p_req --> p_out: create_project
```

The request has no legal settings: the server enables its recommended licenses.
A rejection by the server gives a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].

[`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] (`project/legal.py`) reads the legal settings of
the server first.
It sends a [`License`][dsp_vre.vre_project.License] as `http://rdfh.ch/licenses/<slug>`
(`license_iri`).
The server replaces all three resource-side settings in one request.
Thus it sends the values of the server for the settings that it skips.
