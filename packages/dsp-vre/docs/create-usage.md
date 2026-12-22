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
- `dsp-tools` stops after the first result with a problem, because the next items can refer to the items that failed.
- With `--exit-if-exists`, `dsp-tools` calls `create_project()`. If the project exists, the report holds `AlreadyExists`,
  and `dsp-tools` stops with the exit code `3`, as today.
  Without it, `dsp-tools` calls `create_or_skip_project()`, and then the other operations. They skip the items that exist.
  `dsp-vre` does not make this decision.
- The sketch shows three cases: the happy path, invalid input, and a project that exists.

## The Flow

1. `dsp-tools` parses the JSON project file into `dsp-vre` objects.
2. `connect()` logs in. A `Failure` stops the command.
3. `create_project()` or `create_or_skip_project()` validates the project and creates it.
4. Each next operation validates its own input. Then it writes its items to the server and reports the progress.
5. `dsp-tools` prints the results and returns the exit code.

Each operation validates its input before its first write.
If the input is invalid, it returns a `Failure` with `InvalidInput` and writes nothing.
But an operation does not validate the input of the next operations.
Thus a problem in a data model stops the command after the project, the groups and the users are on the server.

## The Input

The parsing gives the same objects as in [Example: Set Up a Project](create-interface.md#example-set-up-a-project):

```python
biblio = names("biblio")

data_model = DataModel(name="biblio", label="Bibliography")
title = text_one_line_property(biblio.prop("title"), label=Label(en="Title"))
note = text_multi_line_property(biblio.prop("note"), label=Label(en="Note"))
book = plain_class(
    biblio.cls("Book"),
    label=Label(en="Book"),
    cardinalities=(one_cardinality(biblio.prop("title")), zero_or_more_cardinality(biblio.prop("note"))),
)
project = vre_project.project(
    shortcode="0854",
    shortname="daschland",
    longname="Daschland",
    description=Description(en="A project"),
    keywords=["art"],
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
        case vre_results.Failure(problem=problem):
            print(problem.to_string())
            return 1
        case vre_results.Success(value=session):
            pass

    results = list(_until_first_problem(_operations(session, parsed, exit_if_exists)))
    return _report(results)


def _operations(session: Session, parsed: ParsedProjectFile, exit_if_exists: bool) -> Iterator[Callable[[], Result]]:
    """The operations in the order of the set-up, for each part that the file has."""
    create_first = create_project if exit_if_exists else create_or_skip_project
    yield partial(create_first, session, parsed.project, parsed.legal_settings, on_progress=progress_bar("project"))
    shortcode = parsed.project.shortcode
    if settings := parsed.permission_settings:
        yield partial(
            set_permission_settings, session, shortcode, settings, on_progress=progress_bar("permission settings")
        )
    if vocabularies := parsed.controlled_vocabularies:
        yield partial(
            create_or_skip_controlled_vocabularies,
            session,
            shortcode,
            vocabularies,
            on_progress=progress_bar("controlled vocabularies"),
        )
    if groups := parsed.groups:
        yield partial(create_or_skip_groups, session, shortcode, groups, on_progress=progress_bar("groups"))
    if users := parsed.users:
        yield partial(create_or_ensure_users, session, users, on_progress=progress_bar("users"))  # needs no project
    if memberships := parsed.memberships:
        yield partial(add_or_skip_memberships, session, shortcode, memberships, on_progress=progress_bar("memberships"))
    if parsed.data_models or parsed.classes or parsed.properties:
        yield partial(
            create_or_skip_data_model,
            session,
            shortcode,
            data_models=parsed.data_models,
            classes=parsed.classes,
            properties=parsed.properties,
            on_progress=progress_bar("data model"),
        )


def _until_first_problem(operations: Iterable[Callable[[], Result]]) -> Iterator[Result]:
    for operation in operations:
        result = operation()
        yield result
        if _problems(result):
            return
```

## Progress

`dsp-vre` calls `on_progress` with one `Progress` for each entry of the report: the entry, the count and the total.
Each operation gets a callback of its own, which shows one `tqdm` bar.
If the user presses Ctrl-C, the exception goes through the operation, and the bar stays as it is:

```python
def progress_bar(name: str) -> Callable[[Progress], None]:
    bar = tqdm(desc=name)

    def on_progress(event: Progress) -> None:
        bar.total = event.total
        bar.update()
        if event.done == event.total:
            bar.close()

    return on_progress
```

## The Result

Each operation returns a `Success` with a report, or a `Failure`.
An error of the server is a `Failure` with `Stopped`, never an exception.
Each result except the last has no problem. Thus the last result gives the exit code:

```python
def _report(results: Sequence[Result]) -> int:
    _print_items(results)
    problems = _problems(results[-1])
    if not problems:
        print("The project is set up.")
        return 0
    print(BOLD_RED + "The command stopped. The items before the problem are on the server." + RESET_TO_DEFAULT)
    for problem in problems:
        print(f"    - {problem.to_string()}")
        logger.error(problem.to_string())
    if len(results) == 1 and any(isinstance(x, AlreadyExists) for x in problems):
        return EXIT_CODE_PROJECT_ALREADY_EXISTS
    return 1


def _problems(result: Result) -> tuple[Problem, ...]:
    match result:
        case Success(value=report):
            return report.failed
        case Failure(problem=problem):
            return (problem,)


def _print_items(results: Sequence[Result]) -> None:
    done = [x for result in results for x in _entries(result) if isinstance(x.outcome, Success)]
    existing = [x for x in done if isinstance(x.outcome.value, Existing)]
    print(f"Items written: {len(done) - len(existing)}.")
    print(f"Items skipped because they exist on the server: {len(existing)}.")
    for entry in existing:
        print(f"    - {entry.step.to_string()}")


def _entries(result: Result) -> tuple[Entry, ...]:
    """A run that a defect stopped also has a report."""
    match result:
        case Success(value=report) | Failure(problem=Stopped(report=report)):
            return report.entries
        case Failure():
            return ()
```

`to_string()` of `InvalidInput` holds one line for each problem of the input.

## Case 1: Happy Path

The project does not exist on the server. The file has a project, and one data model with a class and two properties.
The console shows:

```text
project                  100%|██████████| 1/1
data model               100%|██████████| 6/6
Items written: 7.
Items skipped because they exist on the server: 0.
The project is set up.
```

The data model has six writes: the data model, the class, the two properties and the two cardinalities.
The exit code is `0`.

For a second run, the user adds the data model `persons` with the property `name` and the class `Person` to the file.
Without `--exit-if-exists`, the run skips the items that exist, and adds the new ones:

```text
project                  100%|██████████| 1/1
data model               100%|██████████| 10/10
Items written: 4.
Items skipped because they exist on the server: 7.
    - shortcode='0854'
    - data_model='biblio'
    - biblio:Book
    - biblio:Book / biblio:title
    - biblio:Book / biblio:note
    - biblio:title
    - biblio:note
The project is set up.
```

The skipped items are in the order of the report.
A skipped item does not change on the server, also if the file has a different version of it.

## Case 2: Invalid Input

The project shortcode is `85`. The operation finds the problem before its first write. The console shows:

```text
project: 0it
Items written: 0.
Items skipped because they exist on the server: 0.
The command stopped. The items before the problem are on the server.
    - shortcode='85': the input is not valid.
- shortcode='85': The shortcode '85' is not valid.
```

The exit code is `1`. No operation wrote to the server.

The shortcode is valid now. The class `Book` has no label and refers to the property `author`, which does not exist.
The first operation creates the project. Then `create_or_skip_data_model()` finds all problems of the data model in one
call, before its first write:

```text
project                  100%|██████████| 1/1
data model: 0it
Items written: 1.
Items skipped because they exist on the server: 0.
The command stopped. The items before the problem are on the server.
    - shortcode='0854': the input is not valid.
- biblio:Book: The label has no language.
- biblio:Book: The reference to 'biblio:author' does not resolve.
```

The exit code is `1`. The project is on the server.
After a fix of the file, a run without `--exit-if-exists` adds the data model.

## Case 3: The Project Exists

The user gives `--exit-if-exists`, and the project `0854` exists on the server. The console shows:

```text
project                  100%|██████████| 1/1
Items written: 0.
Items skipped because they exist on the server: 0.
The command stopped. The items before the problem are on the server.
    - shortcode='0854': exists on the server.
```

The exit code is `3`. Nothing changed on the server.
