# Project

A project holds all other items.
Build it with `projects.project`, and give it to `projects.create_project`.
Only a system admin can create a project. See the [example](workflows/set-up-project.md#example).

The legal settings are optional. Build them with `legal.settings`, and give them to `legal.set_legal_settings`.
Without them, the project keeps the default legal settings of the server.
A setting that the server has is skipped, and an enabled license is skipped.
The result lists each one in `skipped`.

```python
from dsp_vre.project import legal
from dsp_vre.project.models.legal_settings import License

legal_settings = legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.CC_0_1_0],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
```

## Reference

::: dsp_vre.project.projects

::: dsp_vre.project.legal

### Dataclasses

::: dsp_vre.project.models.project
    options:
        heading_level: 4

::: dsp_vre.project.models.legal_settings
    options:
        heading_level: 4
