# How `dsp-tools create` Uses `dsp-vre`

This document shows how `dsp-tools create` calls the operations of `dsp-vre` that create a project.
The interface is in [create-interface.md](create-interface.md).
`dsp-tools create` does not call `dsp-vre` yet, thus the code here is a sketch in Markdown, not code that runs.

The sketch leaves out the parsing of the JSON project file.
It starts with the Python objects that the parsing gives.

## Decisions for This Sketch

- `dsp-tools` calls the operations in the order of the set-up.
  See [Set up a project](user/workflows/set-up-project.md).
  It calls an operation only if the file has items for it.
- `dsp-tools` stops after the first result that is not a `Success`,
  because the next items can refer to the items that failed.
- `dsp-tools` first calls `create_project()`. If the project exists, the result is a `Failure` with `AlreadyExists`.
  With `--exit-if-exists`, `dsp-tools` stops with the exit code `3`, as today.
  Without it, `dsp-tools` calls the other operations. They skip the items that exist.
  `dsp-vre` does not make this decision.
- `dsp-tools` prints the problems as one flat list, sorted by `sort_problems()`.
- The sketch shows three cases: the happy path, invalid input, and a project that exists.

## The Flow

1. `dsp-tools` parses the JSON project file into `dsp-vre` objects.
2. `connect()` logs in. A `Failure` stops the command.
3. `create_project()` validates the project and creates it.
   If the project exists, `dsp-tools` stops or continues.
4. Each next operation validates its own input. Then it writes its items to the server and reports the progress.
5. `dsp-tools` prints the results and returns the exit code.

Each operation validates its input before its first write.
If the input is invalid, it returns `Failure` and writes nothing.
But an operation does not validate the input of the next operations.
Thus a problem in a data model stops the command after the project, the groups and the users are on the server.
`add_data_model(..., dry_run=True)` validates the data models without a write, but the project must exist.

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

`parsed` holds these objects. Its fields are `project`, `legal_settings`, `permission_settings`,
`controlled_vocabularies`, `groups`, `users`, `memberships`, `data_models`, `classes` and `properties`.
A part that the file does not have is `None` or an empty tuple.

## The Command

`create()` in `dsp-tools` returns the exit code. The CLI gives it to `sys.exit()`.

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
        first = create_project(session, project=parsed.project, on_progress=on_progress)
        if _project_exists(first):
            if exit_if_exists:
                _print_problems("The project exists. Nothing was written to the server.", first.problems)
                return EXIT_CODE_PROJECT_ALREADY_EXISTS
            results: list[Result[ProblemType]] = []
        elif isinstance(first, Failure):
            return _report([first])
        else:
            results = [first]
        results.extend(_until_first_problem(_operations(session, parsed, on_progress)))
    return _report(results)


def _operations(
    session: Session, parsed: ParsedProjectFile, on_progress: Callable[[ProgressEvent], None]
) -> Iterator[Callable[[], Result[ProblemType]]]:
    """The operations after create_project, in the order of the set-up, for each part that the file has."""
    project = {"shortcode": parsed.project.shortcode, "on_progress": on_progress}
    if parsed.legal_settings:
        yield partial(set_legal_settings, session, settings=parsed.legal_settings, **project)
    if parsed.permission_settings:
        yield partial(set_permission_settings, session, settings=parsed.permission_settings, **project)
    if parsed.controlled_vocabularies:
        yield partial(
            add_controlled_vocabulary, session, controlled_vocabularies=parsed.controlled_vocabularies, **project
        )
    if parsed.groups:
        yield partial(add_group, session, groups=parsed.groups, **project)
    if parsed.users:
        yield partial(add_user, session, users=parsed.users, on_progress=on_progress)  # needs no project
    if parsed.memberships:
        yield partial(add_membership, session, memberships=parsed.memberships, **project)
    if parsed.data_models or parsed.classes or parsed.properties:
        yield partial(
            add_data_model,
            session,
            data_models=parsed.data_models,
            classes=parsed.classes,
            properties=parsed.properties,
            **project,
        )


def _until_first_problem(
    operations: Iterable[Callable[[], Result[ProblemType]]],
) -> Iterator[Result[ProblemType]]:
    for operation in operations:
        result = operation()
        yield result
        if not isinstance(result, Success):
            return
```

## Progress

`dsp-vre` calls `on_progress` with one of three events:

- `StepStarted(step, total)` before the first item of a step.
- `ItemDone(step, done, total)` after each item. An item that exists on the server also counts as done.
- `StepFinished(step)` after the last item.

`dsp-tools` shows one `tqdm` bar for each step.
All operations of one command share one callback.
The callback must remember the bars between calls. A closure holds them.
A context manager closes the open bars if an operation stops, or if the user presses Ctrl-C:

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
    ProgressStep.PROJECT: "project",
    ProgressStep.LEGAL_SETTINGS: "legal settings",
    ProgressStep.DATA_MODELS: "data models",
    ProgressStep.CLASSES: "classes",
    ProgressStep.PROPERTIES: "properties",
    ProgressStep.CARDINALITIES: "cardinalities",
    ProgressStep.PERMISSIONS: "permissions",
    # ... one name for each ProgressStep
}
```

`ProgressStep` is an enum, thus `dsp-tools` chooses the text of each step.
A step with no items in the input sends no events.

## The Result

Each operation returns `Success`, `PartialSuccess` or `Failure`.
An error of the server is also one of the three results, never an exception.
`match` checks that `dsp-tools` handles each variant.
A function for the results of several operations takes `Result[ProblemType]`: the union of all problem kinds.
A function for one operation takes its own union, for example `Result[CreateProjectProblem]`.
Each result except the last is a `Success`. Thus the last result gives the exit code:

```python
def _report(results: Sequence[Result[ProblemType]]) -> int:
    _print_items(results)
    match results[-1] if results else Success():
        case Success():
            print("The project is set up.")
            return 0
        case PartialSuccess(failed=failed):
            _print_problems("Some items were not written. The command stopped.", failed)
            return 1
        case Failure(problems=problems):
            _print_problems("The command stopped. The items before this operation are on the server.", problems)
            return 1


def _project_exists(result: Result[CreateProjectProblem]) -> TypeGuard[Failure[CreateProjectProblem]]:
    """`TypeGuard` tells the type checker that `result` is a `Failure` if the function returns `True`."""
    match result:
        case Failure(problems=(ProblemDetails(detail=AlreadyExists(), context=ProjectContext()),)):
            return True
        case _:
            return False


def _print_problems(header: str, problems: tuple[ProblemDetails[ProblemType], ...]) -> None:
    print(BOLD_RED + header + RESET_TO_DEFAULT)
    for problem in sort_problems(problems):
        print(f"    - {problem.to_string()}")
        logger.error(problem.to_dict())  # the log file gets the structured values


def _print_items(results: Sequence[Result[ProblemType]]) -> None:
    written = [x for x in results if isinstance(x, Success | PartialSuccess)]
    created = [item for x in written for item in x.created]
    updated = [item for x in written for item in x.updated]
    skipped = [item for x in written for item in x.skipped]
    print(f"Items created: {len(created)}. Items updated: {len(updated)}.")
    print(f"Items skipped because they exist on the server: {len(skipped)}.")
    for item in skipped:
        print(f"    - {item.context.to_string()}")
```

## Case 1: Happy Path

The project does not exist on the server. `dsp-tools` calls `create_project()`, then `add_data_model()`.
The console shows:

```text
project                  100%|██████████| 1/1
data models              100%|██████████| 1/1
classes                  100%|██████████| 1/1
properties               100%|██████████| 2/2
cardinalities            100%|██████████| 1/1
Items created: 5. Items updated: 0.
Items skipped because they exist on the server: 0.
The project is set up.
```

The exit code is `0`.
The input has no private items, thus `add_data_model()` sends no `PERMISSIONS` step.

A second run finds the project. Thus, `dsp-tools` calls the other operations, which add only.
For example, the user adds the data model `persons` with the property `name` and the class `Person` to the file.
The data model `biblio` exists, thus the run skips it with its properties and its class.
`create_project()` starts the `project` step and stops, because the project exists:

```text
project                    0%|          | 0/1
data models              100%|██████████| 2/2
classes                  100%|██████████| 2/2
properties               100%|██████████| 3/3
cardinalities            100%|██████████| 2/2
Items created: 3. Items updated: 0.
Items skipped because they exist on the server: 4.
    - data_model='biblio'
    - biblio:Book
    - biblio:title
    - biblio:note
The project is set up.
```

The skipped items are in the order of the writes.
A skipped item does not change on the server, also if the file has a different version of it.

## Case 2: Invalid Input

The project shortcode is `85`. `create_project()` finds the problem before its first write. The console shows:

```text
The command stopped. The items before this operation are on the server.
    - shortcode='85': The shortcode '85' is not valid.
```

The exit code is `1`. No operation wrote to the server.

The shortcode is valid now. The class `Book` has no label and refers to the property `author`, which does not exist.
`create_project()` creates the project. Then `add_data_model()` finds all problems of the data model in one call,
before its first write:

```text
project                  100%|██████████| 1/1
Items created: 1. Items updated: 0.
Items skipped because they exist on the server: 0.
The command stopped. The items before this operation are on the server.
    - biblio:Book: The label has no language.
    - biblio:Book: The reference to 'biblio:author' does not resolve.
```

The exit code is `1`. The project is on the server.
After a fix of the file, a run without `--exit-if-exists` adds the data model.
The order comes from `sort_problems()`: first by the kind of context, in the order of the set-up.
Then the problems sort by the fields of the context, and by the detail.

## Case 3: The Project Exists

The user gives `--exit-if-exists`, and the project `0854` exists on the server. The console shows:

```text
project                    0%|          | 0/1
The project exists. Nothing was written to the server.
    - shortcode='0854': The item already exists on the server.
```

The exit code is `3`.
Without `--exit-if-exists`, `dsp-tools` calls the other operations, as in the second run of Case 1.
