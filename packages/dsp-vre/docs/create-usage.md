# How `dsp-tools create` Uses `dsp-vre`

!!! warning "Replaced"

    `set_up_project` and `add_to_project` do not exist. Each operation writes one kind of item,
    and the caller calls them in order. See [Set up a project](user/workflows/set-up-project.md).

This document shows how `dsp-tools create` calls the create interface of `dsp-vre`.
The interface is in [create-interface.md](create-interface.md).
The interface has no implementation yet, thus the code here is a sketch in Markdown, not code that runs.

The sketch leaves out the parsing of the JSON project file.
It starts with the Python objects that the parsing gives.

## Decisions for This Sketch

- `dsp-tools` first calls `set_up_project()`. If the project exists, the result is a `Failure` with `AlreadyExists`.
  With `--exit-if-exists`, `dsp-tools` stops with the exit code `3`, as today.
  Without it, `dsp-tools` calls `add_to_project()` with the same input. `dsp-vre` does not make this decision.
- `dsp-tools` prints the problems as one flat list, sorted by `sort_problems()`.
- The sketch shows three cases: the happy path, invalid input, and a project that exists.

## The Flow

1. `dsp-tools` parses the JSON project file into `dsp-vre` objects.
2. `connect()` logs in. A `Failure` stops the command.
3. `set_up_project()` validates the complete input. Then it writes the items to the server and reports the progress.
   If the project exists, `dsp-tools` stops or calls `add_to_project()`.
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
title = properties.text_one_line(biblio.prop("title"), label=Label(en="Title"))
note = properties.text_multi_line(biblio.prop("note"), label=Label(en="Note"))
book = classes.plain(
    biblio.cls("Book"),
    label=Label(en="Book"),
    cardinalities=(cardinalities.one(biblio.prop("title")), cardinalities.zero_or_more(biblio.prop("note"))),
)
project = projects.project(
    shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A project")
)
```

## The Command

`create()` in `dsp-tools` returns the exit code. The CLI gives it to `sys.exit()`.
`parsed.parts` holds the parameters that both operations take, for example `classes` and `users`.

```python
EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


def create(project_file: Path, creds: ServerCredentials, exit_if_exists: bool) -> int:
    parsed = parse_project_file(project_file)  # gives the dsp-vre objects, not in this sketch

    match connect(server=creds.server, email=creds.user, password=creds.password):
        case Failure(problems=problems):
            _print_problems("Cannot log in.", problems)
            return 1
        case Connected(session=session):
            pass

    with _progress_bars() as on_progress:
        result = set_up_project(session, project=parsed.project, on_progress=on_progress, **parsed.parts)
    if not _project_exists(result) or exit_if_exists:
        return _report(result)

    with _progress_bars() as on_progress:
        result = add_to_project(session, shortcode=parsed.project.shortcode, on_progress=on_progress, **parsed.parts)
    return _report(result)
```

## Progress

`dsp-vre` calls `on_progress` with one of three events:

- `StepStarted(step, total)` before the first item of a step.
- `ItemDone(step, done, total)` after each item. An item that exists on the server also counts as done.
- `StepFinished(step)` after the last item.

`dsp-tools` shows one `tqdm` bar for each step.
The callback must remember the bars between calls. A closure holds them.
A context manager closes the open bars if the user presses Ctrl-C:

```python
@contextmanager
def _progress_bars() -> Iterator[Callable[[ProgressEvent], None]]:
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

    try:
        yield on_progress
    finally:
        for bar in bars.values():
            bar.close()


_STEP_NAMES = {
    ProgressStep.VALIDATION: "validation",
    ProgressStep.PROJECT: "project",
    ProgressStep.DATA_MODELS: "data models",
    ProgressStep.CLASSES: "classes",
    ProgressStep.PROPERTIES: "properties",
    ProgressStep.CARDINALITIES: "cardinalities",
    ProgressStep.PERMISSIONS: "permissions",
    # ... one name for each ProgressStep
}
```

`ProgressStep` is an enum, thus `dsp-tools` chooses the text of each step.
`VALIDATION` has one item: the complete input.
A step with no items in the input sends no events.

## The Result

`set_up_project()` returns `Success`, `PartialSuccess` or `Failure`.
An error of the server is also one of the three results, never an exception.
`match` checks that `dsp-tools` handles each variant.
A `Failure` with only `AlreadyExists` on the project means that the project exists:

```python
def _report(result: Success | PartialSuccess | Failure) -> int:
    match result:
        case Success(created=created, skipped=skipped):
            _print_items(created, skipped)
            print("The project is set up.")
            return 0
        case PartialSuccess(created=created, skipped=skipped, failed=failed):
            _print_items(created, skipped)
            _print_problems("Some items were not created.", failed)
            return 1
        case Failure(problems=problems) if _project_exists(result):
            _print_problems("The project exists. Nothing was written to the server.", problems)
            return EXIT_CODE_PROJECT_ALREADY_EXISTS
        case Failure(problems=problems):
            _print_problems("Nothing was written to the server.", problems)
            return 1


def _project_exists(result: Result) -> bool:
    match result:
        case Failure(problems=(ProblemDetails(detail=AlreadyExists(), context=ProjectContext()),)):
            return True
        case _:
            return False


def _print_problems(header: str, problems: tuple[ProblemDetails, ...]) -> None:
    print(BOLD_RED + header + RESET_TO_DEFAULT)
    for problem in sort_problems(problems):
        print(f"    - {problem.to_string()}")
        logger.error(problem.to_dict())  # the log file gets the structured values


def _print_items(created: tuple[CreatedItem, ...], skipped: tuple[SkippedItem, ...]) -> None:
    print(f"Items created: {len(created)}. Items skipped because they exist on the server: {len(skipped)}.")
    for item in skipped:
        print(f"    - {item.context.to_string()}")
```

## Case 1: Happy Path

The project does not exist on the server. The console shows:

```text
validation               100%|██████████| 1/1
project                  100%|██████████| 1/1
data models              100%|██████████| 1/1
classes                  100%|██████████| 1/1
properties               100%|██████████| 2/2
cardinalities            100%|██████████| 1/1
permissions              100%|██████████| 1/1
Items created: 5. Items skipped because they exist on the server: 0.
The project is set up.
```

The exit code is `0`.

A second run finds the project. Thus, `dsp-tools` calls `add_to_project()`, which adds only.
For example, the user adds the data model `persons` with the property `name` and the class `Person` to the file.
The data model `biblio` exists, thus the run skips it with its properties and its class.
The second run shows the validation of `set_up_project()`, then the steps of `add_to_project()`:

```text
validation               100%|██████████| 1/1
validation               100%|██████████| 1/1
data models              100%|██████████| 2/2
classes                  100%|██████████| 2/2
properties               100%|██████████| 3/3
cardinalities            100%|██████████| 2/2
permissions              100%|██████████| 1/1
Items created: 3. Items skipped because they exist on the server: 4.
    - data_model='biblio'
    - biblio:title
    - biblio:note
    - biblio:Book
The project is set up.
```

The skipped items are in the order of the writes.
A skipped item does not change on the server, also if the file has a different version of it.

## Case 2: Invalid Input

The class `Book` has no label and refers to the property `author`, which does not exist.
The project shortcode is `85`.
`set_up_project()` finds all problems in one call, before the first write. The console shows:

```text
validation               100%|██████████| 1/1
Nothing was written to the server.
    - shortcode='85': The shortcode '85' is not valid.
    - biblio:Book: The label has no language.
    - biblio:Book: The reference to 'biblio:author' does not resolve.
```

The exit code is `1`.
The order comes from `sort_problems()`: first by the kind of context, in the order of the set-up.
Thus, the project comes before the class. Then the problems sort by the fields of the context, and by the detail.

## Case 3: The Project Exists

The user gives `--exit-if-exists`, and the project `0854` exists on the server. The console shows:

```text
validation               100%|██████████| 1/1
The project exists. Nothing was written to the server.
    - shortcode='0854': The item already exists on the server.
```

The exit code is `3`.
Without `--exit-if-exists`, `dsp-tools` calls `add_to_project()`, as in the second run of Case 1.
