# Set Up a Project

`dsp_vre.set_up` has two operations that write many items in one run:

- `set_up_project` creates a new project and all its items.
- `add_to_project` adds items to a project that exists.

Both operations take the items as keyword arguments. Each argument has the default `()`.
The domain pages describe the items:
[Project](../project.md), [Permissions](../permissions.md), [Data model](../data-model.md) and
[Controlled vocabularies](../controlled-vocabularies.md).

## Example

The example creates a project with one controlled vocabulary, one data model with one class, and one user.

```python
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import Success
from dsp_vre.names import names
from dsp_vre.permissions import memberships
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.project import projects
from dsp_vre.refs import controlled_vocabulary_ref
from dsp_vre.session import connect
from dsp_vre.set_up import set_up_project
from dsp_vre.texts import comments
from dsp_vre.texts import descriptions
from dsp_vre.texts import labels

biblio = names("biblio")

match connect(server="http://0.0.0.0:3333", email="root@example.com", password="test"):
    case Failure(problems=problems):
        raise SystemExit("\n".join(p.to_string() for p in problems))
    case connected:
        session = connected.session

result = set_up_project(
    session,
    project=projects.project(
        shortcode="4123",
        shortname="biblio-demo",
        longname="A bibliography",
        descriptions=descriptions(en="Books and their authors."),
    ),
    controlled_vocabularies=[
        controlled_vocabularies.controlled_vocabulary(
            name="genres",
            labels=labels(en="Genres"),
            comments=comments(en="The literary genres."),
            nodes=[
                controlled_vocabularies.node(name="novel", labels=labels(en="Novel")),
                controlled_vocabularies.node(name="poetry", labels=labels(en="Poetry")),
            ],
        )
    ],
    data_models=[data_models.data_model(name="biblio", label="Bibliography")],
    properties=[
        properties.text_one_line(data_model="biblio", name="title", labels=labels(en="Title")),
        properties.controlled_vocabulary(
            data_model="biblio",
            name="hasGenre",
            labels=labels(en="Genre"),
            controlled_vocabulary=controlled_vocabulary_ref(name="genres"),
        ),
    ],
    classes=[
        classes.plain(
            data_model="biblio",
            name="Book",
            labels=labels(en="Book"),
            cardinalities=[
                cardinalities.one(biblio.prop("title")),
                cardinalities.zero_or_one(biblio.prop("hasGenre")),
            ],
        )
    ],
    users=[
        users.user(
            username="editor",
            email="editor@example.com",
            given_name="Ed",
            family_name="Itor",
            password="a-long-password",
        )
    ],
    memberships=[memberships.membership(username="editor", role=ProjectRole.WRITE)],
)

match result:
    case Success(created=created, skipped=skipped):
        print(f"Created {len(created)} items, skipped {len(skipped)}.")
    case PartialSuccess(failed=failed):
        print("\n".join(p.to_string() for p in failed))
    case Failure(problems=problems):
        print("\n".join(p.to_string() for p in problems))
```

The `match` statements cover all cases: `connect` returns `Connected | Failure`, and `set_up_project` returns
`Success | PartialSuccess | Failure`.

## Differences of the Two Operations

| Situation                    | `set_up_project`               | `add_to_project`                         |
| ---------------------------- | ------------------------------ | ---------------------------------------- |
| The project exists           | `Failure` with `AlreadyExists` | Adds the items                           |
| The project does not exist   | Creates the project            | `Failure` with `NotFound`                |
| An item exists on the server | Skipped                        | Skipped                                  |
| Default permissions          | Creates them                   | Adds only the overrules of the new items |

## The Run

A run has these steps:

1. Read the project from the server: the project, its data models, controlled vocabularies, groups and members,
   and all users of the server.
2. Validate the complete input together with the items on the server.
   If there is a problem, the result is a `Failure` and the run writes nothing.
3. If `dry_run=True`, stop here. The result is an empty `Success`.
4. Write the items in this order: project, controlled vocabularies, groups, users, memberships, data models, classes,
   properties, cardinalities, permissions.

The order of the steps is `ProgressStep`. See [Progress](../working-with-dsp-vre/progress.md).

## Items That Exist

The run does not change an item that exists. The result lists it in `skipped`:

- A user exists if its username or its email is on the server.
- A membership exists if the user is a member of the project.
- A data model that exists is skipped. Its new classes and properties are added.
- A class that exists gets no cardinalities.

## Errors of the Server

An error of the server before the first write gives a `Failure`.
An error during the writes stops the run. The result is a `PartialSuccess`.
It holds the items of the complete steps and the problem of the server.
Call `add_to_project` with the same input to add the rest.
The items that exist are skipped.

!!! note

    If the server stops the run during the classes, the classes that it created get no cardinalities on the next run.

## Not Supported Yet

The input can describe some features that the run cannot write yet.
The validation reports them as `NotSupportedYet`, and the result is a `Failure`:

| Feature                                          | Context of the problem      |
| ------------------------------------------------ | --------------------------- |
| `ProjectRole.READ` in a membership               | `MembershipContext`         |
| `restricted_view` in the permission settings     | `PermissionSettingsContext` |
| A cardinality with `visibility=PRIVATE`          | The class                   |
| `file_visibility=PRIVATE` on a class with a file | The class                   |

## Reference

::: dsp_vre.set_up
