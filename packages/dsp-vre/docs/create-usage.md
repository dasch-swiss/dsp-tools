# How `dsp-tools create` Uses `dsp-vre`

This document shows how `dsp-tools create` calls the create interface of `dsp-vre`.
The interface is in [create-interface.md](create-interface.md).
The interface has no implementation yet, thus the code here is a sketch in Markdown, not code that runs.

The sketch leaves out the parsing of the JSON project file.
It starts with the Python objects that the parsing gives.

## Decisions for This Sketch

- `set_up_project()` blocks until it is done. It reports the progress through the callback `on_progress`.
- `create` has no resume. A second run of `create` skips the items that exist, thus it continues an interrupted run.
  As a result, `set_up_project()` does not return `Interrupted`.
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
def create(project_file: Path, creds: ServerCredentials) -> bool:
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
        on_progress=_progress_bars(),
    )
    return _report(result)
```

## Progress

`dsp-vre` calls `on_progress` with a `ProgressEvent(step, done, total)` after each item that it writes.
`dsp-tools` shows one `tqdm` bar for each step.

The callback must remember the bars between calls. A closure holds them:

```python
def _progress_bars() -> Callable[[ProgressEvent], None]:
    bars: dict[str, tqdm] = {}

    def on_progress(event: ProgressEvent) -> None:
        if event.step not in bars:
            bars[event.step] = tqdm(total=event.total, desc=event.step)
        bar = bars[event.step]
        bar.n = event.done
        bar.refresh()
        if event.done == event.total:
            bar.close()

    return on_progress
```

The steps in this sketch are an assumption. The interface does not define them yet:

| Step                      | `total`                                       |
|---------------------------|-----------------------------------------------|
| `validation`              | 1. Gets the existing data models and checks.  |
| `project`                 | 1                                             |
| `settings`                | Legal settings and permission settings        |
| `controlled vocabularies` | Number of vocabularies                        |
| `groups`                  | Number of groups                              |
| `users`                   | Number of users                               |
| `memberships`             | Number of memberships                         |
| `data models`             | Number of data models                         |
| `properties`              | Number of properties                          |
| `classes`                 | Number of classes, with their cardinalities   |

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

## Questions That the Sketch Raises

1. `ProgressEvent.step` is a free string. `dsp-tools` cannot rely on the names of the steps, for example to translate them.
   Should the steps be an enum?
2. The callback must keep its own state, because a `ProgressEvent` does not say when a step starts or ends.
   `done == total` marks the end only if `dsp-vre` sends that event.
   Should `ProgressEvent` say "step started" and "step finished"?
3. A `ProgressEvent` reports a count, not the item. Should it also give the context of the item, for a log line per item?
4. `create` has the option `--exit-if-exists`: it stops if the project exists. `set_up_project()` always skips.
   Does `set_up_project()` need an option for this, or does `dsp-tools` drop the option?
5. If the user presses Ctrl-C, `KeyboardInterrupt` goes through `set_up_project()` to `dsp-tools`.
   The items that `dsp-vre` created before are not reported. Is that acceptable, because a second run skips them?
6. `set_up_project()` still declares `Interrupted` in its return type. With no resume for `create`,
   it returns `Success | PartialSuccess | Failure`. Does `resume()` stay for other operations, or is it deleted?
7. The text of a problem comes from `to_string()` of `dsp-vre`. `dsp-tools` cannot group the problems by section,
   for example "Classes", without a `match` on the type of the context. Is the flat, sorted list enough for the user?
