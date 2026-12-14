# dsp-vre

`dsp-vre` is a Python interface to do operations on the DSP-API of a DaSCH Service Platform (DSP) server.
DaSCH tools, DaSCH services and researchers use it in their code.
You do not need to know the endpoints, the JSON-LD format or the IRIs of the DSP-API.

The interface has these properties:

- **Domains**: the operations are grouped by domain, for example the project, the permissions or the data model.
  A workflow combines the operations of several domains in one call.
- **Python objects in and out**: you build the input with factory functions, which give frozen dataclasses.
  The package reads and writes no files.
- **Names instead of IRIs**: the items refer to each other by name. The server gives the IRIs, and the result
  holds them.
- **Results instead of exceptions**: each operation returns a result that holds what it created, what it skipped
  and what failed. Invalid input and errors of the server do not raise an exception.

The package is in an early stage. The interface can change in each release before 1.0.

## Contents

| Page                                                       | Content                                                               |
| ---------------------------------------------------------- | --------------------------------------------------------------------- |
| [Connect](user/working-with-dsp-vre/connect.md)            | Log in, and the rights that each operation needs                      |
| [Progress](user/working-with-dsp-vre/progress.md)          | Progress events of an operation                                       |
| [Results](user/working-with-dsp-vre/results.md)            | Results instead of exceptions                                         |
| [Problems](user/working-with-dsp-vre/problems.md)          | How to read `ProblemDetails`                                          |
| [Project](user/project.md)                                 | The project and its legal settings                                    |
| [Permissions](user/permissions.md)                         | Users, groups, memberships, visibility, permission settings           |
| [Data model](user/data-model.md)                           | Names and references, data models, classes, properties, cardinalities |
| [Controlled vocabularies](user/controlled-vocabularies.md) | Controlled vocabularies and their nodes                               |
| [Set up a project](user/workflows/set-up-project.md)       | The order of the operations, full example                             |
