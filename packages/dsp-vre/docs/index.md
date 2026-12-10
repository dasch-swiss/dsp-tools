# dsp-vre

`dsp-vre` is a Python client library for the DSP-API of a DaSCH Service Platform (DSP) server.
You describe a project, its data model and its users as frozen dataclasses.
One call writes them to the server.
The call returns a result object. It does not raise an exception for invalid input or for an error of the server.

!!! warning "Early stage"

    The interface can change in each release before 1.0.
    Only some operations work. The pages mark the other operations as "Planned".

## Overview

You use the library in three steps:

1. Log in with [`connect`](user/connect.md). It gives a `Session`.
2. Build the items with the factory functions of each module.
   See [Project](user/project.md), [Data model](user/data-model.md),
   [Controlled vocabularies](user/controlled-vocabularies.md) and [Permissions](user/permissions.md).
3. Give all items to [`set_up_project` or `add_to_project`](user/set-up-project.md),
   then use `match` on the [result](user/results.md).

The items refer to each other by name, not by IRI.
For example, a cardinality refers to a property with a `PropertyName`, and a property refers to a controlled
vocabulary with a `ControlledVocabularyRef`.
The server gives the IRIs. The result holds them.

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
