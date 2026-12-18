# Project

A project holds all other items. See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Project Metadata

[`vre_project.project`][dsp_vre._project.projects.project] builds a project.

::: dsp_vre._project.projects

### Legal Settings

The legal settings are optional. [`vre_project.legal_settings`][dsp_vre._project.legal.legal_settings] builds them.
Without them, the project keeps the default legal settings of the server.

```python
{% include "../examples/legal_settings.py" %}
```

::: dsp_vre._project.legal

## Server Operations

::: dsp_vre._project.operations

## Dataclasses

::: dsp_vre._project.models.project

::: dsp_vre._project.models.legal_settings
