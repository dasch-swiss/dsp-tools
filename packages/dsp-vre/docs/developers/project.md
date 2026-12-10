# Project

The project step runs only in `set_up_project`. `add_to_project` reads the project IRI from `ProjectOnServer`.

```mermaid
---
title: Project
---
stateDiagram-v2
    state "Project<br/>ProjectLegalSettings" as p_pub
    state "ParsedProjectMetadata" as p_parsed
    state "dict" as p_req
    state "project IRI" as p_out
    p_pub --> p_parsed: project_metadata
    p_parsed --> p_req: serialise_project
    p_req --> p_out: create_project
```

| Public value | Server value                                     |
| ------------ | ------------------------------------------------ |
| `License`    | `http://rdfh.ch/licenses/<slug>` (`license_iri`) |
| `legal=None` | The default `ProjectLegalSettings()`             |

`create_project` also sets the legal settings.
A rejection by the server gives a `Failure`, because the other steps need the project IRI.
