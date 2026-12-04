# How `dsp-tools create` Uses `dsp-vre`

This document shows how `dsp-tools create` calls the create interface of `dsp-vre`.
The interface is in [create-interface.md](create-interface.md).
The interface has no implementation yet, thus the code here is a sketch in Markdown, not code that runs.

The sketch leaves out the parsing of the JSON project file.
It starts with the Python objects that the parsing gives.

## Decisions for This Sketch

- `set_up_project()` blocks until it is done. It reports the progress through the callback `on_progress`.
- A progress event says when a step starts, when an item is done, and when a step ends.
  It does not name the item.
- `dsp-vre` has no resume. A second run of `create` skips the items that exist, thus it continues an interrupted run.
- If the user presses Ctrl-C, `KeyboardInterrupt` goes through `set_up_project()` to `dsp-tools`.
  The result does not report the items that the stopped run created. The next run skips them.
- `--exit-if-exists` becomes `fail_if_project_exists=True`.
- `dsp-tools` prints the problems as one flat list, sorted by `sort_problems()`.
- The sketch shows two cases: the happy path, and invalid input.

## The Flow

1. `dsp-tools` parses the JSON project file into `dsp-vre` objects.
2. `connect()` logs in. A `Failure` stops the command.
3. `set_up_project()` validates the complete input. Then it writes the items to the server and reports the progress.
4. `dsp-tools` prints the result and returns the exit code.

`set_up_project()` validates before the first write.
If the input is invalid, it returns `Failure` and writes nothing.
Thus, `dsp-tools` needs no separate dry run before the real run.
`dry_run=True` is only for a command that validates and does not write.

## The Input

The parsing gives the same objects as in [Example: Set Up a Project](create-interface.md#example-set-up-a-project):

```python
biblio = names("biblio")

data_model = DataModel(name="biblio", label="Bibliography")
title = properties.text_one_line(data_model="biblio", name="title", labels=Labels(en="Title"))
note = properties.text_multi_line(data_model="biblio", name="note", labels=Labels(en="Note"))
book = classes.plain(
    data_model="biblio",
    name="Book",
    labels=Labels(en="Book"),
    cardinalities=(cardinalities.one(biblio.prop("title")), cardinalities.zero_or_more(biblio.prop("note"))),
)
project = projects.project(shortcode="0854", shortname="daschland", longname="Daschland")
```

## The Command

`create()` in `dsp-tools` returns `True` if the command succeeded. The CLI converts it to the exit code.

```python
def create(project_file: Path, creds: ServerCredentials, exit_if_exists: bool) -> bool:
    parsed = parse_project_file(project_file)  # gives the dsp-vre objects, not in this sketch

    match connect(server=creds.server, email=creds.user, password=creds.password):
        case Failure(problems=problems):
            _print_problems("Cannot log in.", problems)
            return False
        case Connected(session=session):
            pass

    result = set_up_project(
        session,
        project=parsed.project,
        legal_settings=parsed.legal_settings,
        permission_settings=parsed.permission_settings,
        controlled_vocabularies=parsed.controlled_vocabularies,
        data_models=parsed.data_models,
        classes=parsed.classes,
        properties=parsed.properties,
        groups=parsed.groups,
        users=parsed.users,
        memberships=parsed.memberships,
        fail_if_project_exists=exit_if_exists,
        on_progress=_progress_bars(),
    )
    return _report(result)
```

## Progress

`dsp-vre` calls `on_progress` with one of three events:

- `StepStarted(step, total)` before the first item of a step.
- `ItemDone(step, done, total)` after each item.
- `StepFinished(step)` after the last item.

`dsp-tools` shows one `tqdm` bar for each step.
The callback must remember the bars between calls. A closure holds them:

```python
def _progress_bars() -> Callable[[ProgressEvent], None]:
    bars: dict[ProgressStep, tqdm] = {}

    def on_progress(event: ProgressEvent) -> None:
        match event:
            case StepStarted(step=step, total=total):
                bars[step] = tqdm(total=total, desc=_STEP_NAMES[step])
            case ItemDone(step=step, done=done):
                bars[step].n = done
                bars[step].refresh()
            case StepFinished(step=step):
                bars.pop(step).close()

    return on_progress


_STEP_NAMES = {
    ProgressStep.VALIDATION: "validation",
    ProgressStep.PROJECT: "project",
    ProgressStep.DATA_MODELS: "data models",
    ProgressStep.PROPERTIES: "properties",
    ProgressStep.CLASSES: "classes",
    # ... one name for each ProgressStep
}
```

`ProgressStep` is an enum, thus `dsp-tools` chooses the text of each step.
A step with no items in the input sends no events.

## The Result

`set_up_project()` returns `Success`, `PartialSuccess` or `Failure`.
`match` checks that `dsp-tools` handles each variant:

```python
def _report(result: Success | PartialSuccess | Failure) -> bool:
    match result:
        case Success(created=created, skipped=skipped):
            _print_items(created, skipped)
            print("The project is set up.")
            return True
        case PartialSuccess(created=created, skipped=skipped, failed=failed):
            _print_items(created, skipped)
            _print_problems("Some items were not created.", failed)
            return False
        case Failure(problems=problems):
            _print_problems("The input has problems. Nothing was written to the server.", problems)
            return False


def _print_problems(header: str, problems: tuple[ProblemDetails, ...]) -> None:
    print(BOLD_RED + header + RESET_TO_DEFAULT)
    for problem in sort_problems(problems):
        print(f"    - {problem.to_string()}")
        logger.error(problem.to_json())  # the log file gets the structured values


def _print_items(created: tuple[CreatedItem, ...], skipped: tuple[SkippedItem, ...]) -> None:
    print(f"Created {len(created)} items. Skipped {len(skipped)} items that exist on the server.")
    for item in skipped:
        match item.part:
            case WholeItem():
                print(f"    - {item.context.to_string()} exists")
            case PropertyName() as prop:
                print(f"    - {item.context.to_string()}: the cardinality of {prop.to_string()} exists")
```

## Case 1: Happy Path

The project does not exist on the server. The console shows:

```text
validation               100%|██████████| 1/1
project                  100%|██████████| 1/1
data models              100%|██████████| 1/1
properties               100%|██████████| 2/2
classes                  100%|██████████| 1/1
Created 5 items. Skipped 0 items that exist on the server.
The project is set up.
```

The exit code is `0`.

A run after an interrupted run skips what exists.
For example, the first run stopped after the cardinality of `title` on `Book`.
The project, the data model, both properties, the class `Book` and its cardinality of `title` exist.
The second run shows:

```text
validation               100%|██████████| 1/1
classes                  100%|██████████| 1/1
Created 1 items. Skipped 5 items that exist on the server.
    - shortcode='0854' exists
    - data_model='biblio' exists
    - biblio:note exists
    - biblio:title exists
    - biblio:Book: the cardinality of biblio:title exists
The project is set up.
```

`biblio:Book` is not complete on the server, thus its skipped item names only the cardinality that exists.
The created item is `biblio:Book`, because the cardinality of `note` that the run adds reports its class.

## Case 2: Invalid Input

The class `Book` has no labels and refers to the property `author`, which does not exist.
The project shortcode is `85`.
`set_up_project()` finds all problems in one call, before the first write. The console shows:

```text
validation               100%|██████████| 1/1
The input has problems. Nothing was written to the server.
    - shortcode='85': The shortcode '85' is not valid.
    - biblio:Book: The labels have no language.
    - biblio:Book: The reference to 'biblio:author' does not resolve.
```

The exit code is `1`.
The order comes from `sort_problems()`: first by the context, then by the detail.
