# dsp-vre

`dsp-vre` is a Python client library for the DSP-API of a DaSCH Service Platform (DSP) server.

## User Guide

| Page                                                       | Content                                                               | Modules                                                      |
| ---------------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------ |
| [Connect](user/working-with-dsp-vre/connect.md)            | Log in, and the rights that each operation needs                      | `session`                                                    |
| [Progress](user/working-with-dsp-vre/progress.md)          | Progress events during a run                                          | `models.results`                                             |
| [Results](user/working-with-dsp-vre/results.md)            | Results instead of exceptions                                         | `models.results`                                             |
| [Problems](user/working-with-dsp-vre/problems.md)          | How to read `ProblemDetails`                                          | `models.problems`, `models.problem_types`, `models.contexts` |
| [Project](user/project.md)                                 | The project and its legal settings                                    | `project.*`                                                  |
| [Permissions](user/permissions.md)                         | Users, groups, memberships, visibility, permission settings           | `permissions.*`                                              |
| [Data model](user/data-model.md)                           | Names and references, data models, classes, properties, cardinalities | `names`, `refs`, `data_model.*`                              |
| [Controlled vocabularies](user/controlled-vocabularies.md) | Controlled vocabularies and their nodes                               | `controlled_vocabularies.*`                                  |
| [Set up a project](user/workflows/set-up-project.md)       | `set_up_project`, `add_to_project`, `dry_run`, full example           | `set_up`                                                     |

## Developer Guide

| Page                                                             | Content                                                        | Modules                              |
| ---------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------ |
| [Architecture](developers/working-with-dsp-vre/architecture.md)  | Public modules and the private `_create/`                      | `_create`                            |
| [Progress](developers/working-with-dsp-vre/progress.md)          | `StepTracker` and the order of the steps                       | `_create.progress`                   |
| [Problems](developers/working-with-dsp-vre/problems.md)          | From the problems of the server code to the `Result`           | `_create.to_result`                  |
| [Project](developers/project.md)                                 | Conversions of the project step                                | `_create.to_parsed`                  |
| [Permissions](developers/permissions.md)                         | Conversions of groups, users, memberships, permissions         | `_create.to_parsed`, `_create.users` |
| [Data model](developers/data-model.md)                           | Conversions of data models, classes, properties, cardinalities | `_create.to_parsed`                  |
| [Controlled vocabularies](developers/controlled-vocabularies.md) | Conversions of controlled vocabularies                         | `_create.to_parsed`                  |
| [Set up a project](developers/workflows/set-up-project.md)       | One run from the input to the `Result`                         | `_create.pipeline`                   |

The design records are in the `docs/` folder of the package on GitHub:
`adr/0001-public-interface.md`, `create-interface.md` and `create-usage.md`.
