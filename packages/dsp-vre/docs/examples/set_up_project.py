from dsp_vre import vre_controlled_vocabularies
from dsp_vre import vre_data_model
from dsp_vre import vre_permissions
from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session
from dsp_vre import vre_texts


def check(result: vre_results.SummaryResult) -> None:
    """Print what the operation wrote. Stop at the first problem."""
    match result:
        case vre_results.SummarySuccess(created=created, updated=updated, skipped=skipped):
            print(f"Created {len(created)}, updated {len(updated)}, skipped {len(skipped)}.")
        case vre_results.PartialSuccess(failed=problems) | vre_results.SummaryFailure(problems=problems):
            raise SystemExit("\n".join(p.to_string() for p in problems))


# Connect to the server. Stop if the login fails.
match vre_session.connect(server="http://localhost:3333", email="root@example.com", password="test"):
    case vre_results.SummaryFailure(problems=problems):
        raise SystemExit("\n".join(p.to_string() for p in problems))
    case connected:
        session = connected.session

shortcode = "4123"
biblio = vre_data_model.names("biblio")

# 1. The project. Only a system admin can create it.
project = vre_project.project(
    shortcode=shortcode,
    shortname="biblio-demo",
    longname="A bibliography",
    description=vre_texts.description(en="Books and their genres."),
    keywords=["bibliography"],
)
check(vre_project.create_project(session, project=project))

# 2. The settings of the project.
legal_settings = vre_project.legal_settings(
    enabled_media_licenses=[vre_project.License.CC_BY_4_0], data_copyright_holder="DaSCH"
)
check(vre_project.set_legal_settings(session, shortcode=shortcode, settings=legal_settings))
permission_settings = vre_permissions.permission_settings(visibility=vre_permissions.Visibility.PUBLIC)
check(vre_permissions.set_permission_settings(session, shortcode=shortcode, settings=permission_settings))

# 3. The controlled vocabularies, before the properties that refer to them.
genres = vre_controlled_vocabularies.controlled_vocabulary(
    name="genres",
    label=vre_texts.label(en="Genres"),
    comment=vre_texts.comment(en="The literary genres."),
    nodes=[vre_controlled_vocabularies.node(name="novel", label=vre_texts.label(en="Novel"))],
)
check(
    vre_controlled_vocabularies.add_controlled_vocabulary(session, shortcode=shortcode, controlled_vocabularies=genres)
)

# 4. The groups and the users, before the memberships that refer to them.
editors = vre_permissions.group(name="editors", description=vre_texts.description(en="The editors of the books."))
check(vre_permissions.add_group(session, shortcode=shortcode, groups=editors))
editor = vre_permissions.user(
    username="editor", email="editor@example.com", given_name="Ed", family_name="Itor", password="a-long-password"
)
check(vre_permissions.add_user(session, users=editor))
membership = vre_permissions.membership(
    user=vre_permissions.user_account(username="editor", email="editor@example.com"),
    role=vre_permissions.ProjectRole.WRITE,
    groups=["editors"],
)
check(vre_permissions.add_membership(session, shortcode=shortcode, memberships=membership))

# 5. The data model with its properties and classes.
check(
    vre_data_model.add_data_model(
        session,
        shortcode=shortcode,
        data_models=vre_data_model.data_model(biblio, label="Bibliography"),
        properties=[
            vre_data_model.controlled_vocabulary_property(
                biblio.prop("hasGenre"),
                label=vre_texts.label(en="Genre"),
                controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres"),
            )
        ],
        classes=[
            vre_data_model.plain_class(
                biblio.cls("Book"),
                label=vre_texts.label(en="Book"),
                cardinalities=[vre_data_model.one_cardinality(biblio.prop("hasGenre"))],
            )
        ],
    )
)
