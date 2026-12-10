# dsp-vre

`dsp-vre` is a Python client library for the DSP-API of a DaSCH Service Platform (DSP) server.

## Contents

| Page                                                       | Content                                                                     | Modules                                                     |
| ---------------------------------------------------------- | --------------------------------------------------------------------------- | ----------------------------------------------------------- |
| [Connect](user/connect.md)                                 | Log in, and the rights that each operation needs                            | `session`                                                   |
| [Set up a project](user/set-up-project.md)                 | `set_up_project` and `add_to_project`: steps, skip rules, errors, `dry_run` | `set_up`                                                    |
| [Project](user/project.md)                                 | The project and its legal settings                                          | `project.projects`, `project.legal`                         |
| [Data model](user/data-model.md)                           | Names and references, data models, classes, properties, cardinalities       | `names`, `refs`, `data_model.*`                             |
| [Controlled vocabularies](user/controlled-vocabularies.md) | Controlled vocabularies and their nodes                                     | `controlled_vocabularies.controlled_vocabularies`           |
| [Permissions](user/permissions.md)                         | Users, groups, memberships, visibility, permission settings                 | `permissions.*`                                             |
| [Results and problems](user/results.md)                    | `Result`, `ProblemDetails`, problem types, contexts, progress events        | `models.results`, `models.problems`, `models.problem_types` |
| [Create pipeline](developers/create-pipeline.md)           | For developers: the conversions in `_create/`, as diagrams                  | `_create`                                                   |

The design records are in the `docs/` folder of the package on GitHub:
`adr/0001-public-interface.md`, `create-interface.md` and `create-usage.md`.

## Example

The example creates a project with one controlled vocabulary, one data model with one class, and one user.
The other pages refer to this example.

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
