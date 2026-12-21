# Project

A project holds all other items. See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Project Metadata

[`vre_project.project`][dsp_vre.vre_project.project] builds a project.

::: dsp_vre.vre_project.project

### Legal Settings

The legal settings are optional. [`vre_project.legal_settings`][dsp_vre.vre_project.legal_settings] builds them.
Without them, the project keeps the default legal settings of the server.

```python
{% include "../examples/legal_settings.py" %}
```

::: dsp_vre.vre_project.legal_settings

## Server Operations

::: dsp_vre.vre_project.create_project

::: dsp_vre.vre_project.set_legal_settings

## Dataclasses

::: dsp_vre.vre_project.Project

::: dsp_vre.vre_project.License

::: dsp_vre.vre_project.ProjectLegalSettings
