# Project

A project holds all other items. See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Project Metadata

[`vre_project.project`][dsp_vre.vre_project.project] builds a project.

::: dsp_vre.vre_project.project

### Legal Settings

The legal settings are optional. [`vre_project.legal_settings`][dsp_vre.vre_project.legal_settings] builds them.

```python
{% include "../examples/legal_settings.py" %}
```

::: dsp_vre.vre_project.legal_settings

## Server Operations

The operations differ in what they do if the project exists:

| Operation                                                              | The project exists                                                                 | The project does not exist                              |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------- |
| [`create_project`][dsp_vre.vre_project.create_project]                 | The problem [`AlreadyExists`][dsp_vre.vre_results.AlreadyExists]. Nothing changes. | Creates the project with its legal settings.            |
| [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] | The success [`Existing`][dsp_vre.vre_results.Existing]. Nothing changes.           | Creates the project with its legal settings.            |
| [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]         | Replaces the legal settings.                                                       | The problem [`NotFound`][dsp_vre.vre_results.NotFound]. |

[`create_project`][dsp_vre.vre_project.create_project] and
[`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] write the legal settings only for a project that
the call created. Thus a wrong shortcode does not change another project.

If the report of a stopped run shows the project as [`Created`][dsp_vre.vre_results.Created], call
[`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] with the same legal settings.
It writes the missing settings. If the project is [`OutcomeUnknown`][dsp_vre.vre_results.OutcomeUnknown],
first make sure that the project on the server is yours. If it is yours, call
[`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]. If no project has the shortcode, call the operation
again.

!!! attention

    If a run stopped after it created the project, a second call of
    [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] succeeds, but it does not write the missing
    legal settings.

::: dsp_vre.vre_project.create_project

::: dsp_vre.vre_project.create_or_skip_project

::: dsp_vre.vre_project.set_legal_settings

## Dataclasses

::: dsp_vre.vre_project.Project

::: dsp_vre.vre_project.License

::: dsp_vre.vre_project.ProjectLegalSettings

::: dsp_vre.vre_project.ProjectProblem
