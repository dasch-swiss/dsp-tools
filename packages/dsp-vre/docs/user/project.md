# Project

A project holds all other items.
Build it with `projects.project`, and give it to `set_up_project`. See the [example](workflows/set-up-project.md#example).

The legal settings are optional. Build them with `legal.settings`, and give them to `set_up_project` as
`legal_settings`. Without them, the project gets the default legal settings.
`add_to_project` does not change the legal settings: it reports them as skipped.

```python
from dsp_vre.project import legal
from dsp_vre.project.models.legal_settings import License

legal_settings = legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.CC_0_1_0],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
```

!!! note "Planned"

    These operations are not implemented yet:

    - `projects.create_project`: creates only the project.
    - `legal.set_legal_settings`: sets the legal settings of a project that exists.

## Reference

::: dsp_vre.project.projects
    options:
        filters: ["!^_", "!^create_project$"]

::: dsp_vre.project.legal
    options:
        filters: ["!^_", "!^set_legal_settings$"]

### Dataclasses

::: dsp_vre.project.models.project
    options:
        heading_level: 4

::: dsp_vre.project.models.legal_settings
    options:
        heading_level: 4
