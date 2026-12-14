# Project

A project holds all other items. See the [example](workflows/set-up-project.md#example).

## Build the Input

### Project Metadata

`projects.project` builds a project.

::: dsp_vre.project.projects
    options:
        heading_level: 4

### Legal Settings

The legal settings are optional. `legal.settings` builds them.
Without them, the project keeps the default legal settings of the server.

```python
from dsp_vre.project import legal
from dsp_vre.project.models.legal_settings import License

legal_settings = legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.CC_0_1_0],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
```

::: dsp_vre.project.legal
    options:
        heading_level: 4

## Server Operations

- `create_project` creates the project. Only a system admin can create a project.
  If the project exists, the result is a `Failure` with `AlreadyExists`.
- `set_legal_settings` sets the legal settings of a project that exists.
  A setting that the server has is skipped, and an enabled license is skipped.
  The result lists each one in `skipped`.

::: dsp_vre.project.operations

## Dataclasses

::: dsp_vre.project.models.project

::: dsp_vre.project.models.legal_settings
