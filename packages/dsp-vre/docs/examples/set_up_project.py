from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.controlled_vocabularies.operations import add_controlled_vocabulary
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.data_model.operations import add_data_model
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import Result
from dsp_vre.models.results import Success
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import Visibility
from dsp_vre.permissions.operations import add_group
from dsp_vre.permissions.operations import add_membership
from dsp_vre.permissions.operations import add_user
from dsp_vre.permissions.operations import set_permission_settings
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.operations import create_project
from dsp_vre.project.operations import set_legal_settings
from dsp_vre.refs import controlled_vocabulary_ref
from dsp_vre.session import connect
from dsp_vre.texts import comment
from dsp_vre.texts import description
from dsp_vre.texts import label


def check(result: Result) -> None:
    """Print what the operation wrote. Stop at the first problem."""
    match result:
        case Success(created=created, updated=updated, skipped=skipped):
            print(f"Created {len(created)}, updated {len(updated)}, skipped {len(skipped)}.")
        case PartialSuccess(failed=problems) | Failure(problems=problems):
            raise SystemExit("\n".join(p.to_string() for p in problems))


# Connect to the server. Stop if the login fails.
match connect(server="http://localhost:3333", email="root@example.com", password="test"):
    case Failure(problems=problems):
        raise SystemExit("\n".join(p.to_string() for p in problems))
    case connected:
        session = connected.session

shortcode = "4123"
biblio = names("biblio")

# 1. The project. Only a system admin can create it.
project = projects.project(
    shortcode=shortcode,
    shortname="biblio-demo",
    longname="A bibliography",
    description=description(en="Books and their genres."),
)
check(create_project(session, project=project))

# 2. The settings of the project.
legal_settings = legal.settings(enabled_media_licenses=[License.CC_BY_4_0], data_copyright_holder="DaSCH")
check(set_legal_settings(session, shortcode=shortcode, settings=legal_settings))
permission_settings = project_permissions.settings(visibility=Visibility.PUBLIC)
check(set_permission_settings(session, shortcode=shortcode, settings=permission_settings))

# 3. The controlled vocabularies, before the properties that refer to them.
genres = controlled_vocabularies.controlled_vocabulary(
    name="genres",
    label=label(en="Genres"),
    comment=comment(en="The literary genres."),
    nodes=[controlled_vocabularies.node(name="novel", label=label(en="Novel"))],
)
check(add_controlled_vocabulary(session, shortcode=shortcode, controlled_vocabularies=genres))

# 4. The groups and the users, before the memberships that refer to them.
editors = groups.group(name="editors", description=description(en="The editors of the books."))
check(add_group(session, shortcode=shortcode, groups=editors))
editor = users.user(
    username="editor", email="editor@example.com", given_name="Ed", family_name="Itor", password="a-long-password"
)
check(add_user(session, users=editor))
membership = memberships.membership(
    user=users.user_account(username="editor", email="editor@example.com"), role=ProjectRole.WRITE, groups=["editors"]
)
check(add_membership(session, shortcode=shortcode, memberships=membership))

# 5. The data model with its properties and classes.
check(
    add_data_model(
        session,
        shortcode=shortcode,
        data_models=data_models.data_model(biblio, label="Bibliography"),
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
)
