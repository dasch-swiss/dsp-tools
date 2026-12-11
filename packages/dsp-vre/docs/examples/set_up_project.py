from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import Success
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.project import projects
from dsp_vre.refs import controlled_vocabulary_ref
from dsp_vre.session import connect
from dsp_vre.set_up import set_up_project
from dsp_vre.texts import comment
from dsp_vre.texts import description
from dsp_vre.texts import label

# Connect to the server. Stop if the login fails.
match connect(server="http://0.0.0.0:3333", email="root@example.com", password="test"):
    case Failure(problems=problems):
        raise SystemExit("\n".join(p.to_string() for p in problems))
    case connected:
        session = connected.session

# The names of the classes and properties of the data model "biblio".
biblio = names("biblio")

# Write the project and one item of each kind in one run.
result = set_up_project(
    session,
    project=projects.project(
        shortcode="4123",
        shortname="biblio-demo",
        longname="A bibliography",
        description=description(en="Books and their genres."),
    ),
    groups=[groups.group(name="editors", description=description(en="The editors of the books."))],
    users=[
        users.user(
            username="editor",
            email="editor@example.com",
            given_name="Ed",
            family_name="Itor",
            password="a-long-password",
        )
    ],
    memberships=[
        memberships.membership(
            user=users.user_account(username="editor", email="editor@example.com"),
            role=ProjectRole.WRITE,
            groups=["editors"],
        )
    ],
    controlled_vocabularies=[
        controlled_vocabularies.controlled_vocabulary(
            name="genres",
            label=label(en="Genres"),
            comment=comment(en="The literary genres."),
            nodes=[controlled_vocabularies.node(name="novel", label=label(en="Novel"))],
        )
    ],
    data_models=[data_models.data_model(biblio, label="Bibliography")],
    properties=[
        properties.controlled_vocabulary(
            biblio.prop("hasGenre"),
            label=label(en="Genre"),
            controlled_vocabulary=controlled_vocabulary_ref(name="genres"),
        )
    ],
    classes=[
        classes.plain(
            biblio.cls("Book"),
            label=label(en="Book"),
            cardinalities=[cardinalities.one(biblio.prop("hasGenre"))],
        )
    ],
)

# Print what the run wrote, or its problems.
match result:
    case Success(created=created, skipped=skipped):
        print(f"Created {len(created)} items, skipped {len(skipped)}.")
    case PartialSuccess(failed=failed):
        print("\n".join(p.to_string() for p in failed))
    case Failure(problems=problems):
        print("\n".join(p.to_string() for p in problems))
