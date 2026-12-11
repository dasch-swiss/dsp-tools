from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.problem_types import NotSupportedYet
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Label
from dsp_vre.names import names
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

BIBLIO = names("biblio")
LABEL = Label(en="Label")


def _problem(feature: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=NotSupportedYet(feature=feature), context=context)


def test_supported_input_has_no_problems() -> None:
    project_input = ProjectInput(
        shortcode="0854",
        permission_settings=project_permissions.settings(visibility=Visibility.PRIVATE),
        classes=(
            classes.image(BIBLIO.cls("Photo"), label=LABEL, file_visibility=FileVisibility.LIMITED_VIEW),
            classes.plain(BIBLIO.cls("Diary"), label=LABEL, visibility=Visibility.PRIVATE),
        ),
        memberships=(
            memberships.membership(
                user=users.user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE
            ),
        ),
    )
    assert unsupported_problems(project_input) == ()


def test_read_role() -> None:
    project_input = ProjectInput(
        shortcode="0854",
        memberships=(
            memberships.membership(
                user=users.user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.READ
            ),
        ),
    )
    assert unsupported_problems(project_input) == (
        _problem("the role READ", MembershipContext(shortcode="0854", username="jdoe")),
    )


def test_restricted_view() -> None:
    settings = project_permissions.settings(restricted_view=restricted_view.watermark())
    project_input = ProjectInput(shortcode="0854", permission_settings=settings)
    assert unsupported_problems(project_input) == (
        _problem("a restricted view", PermissionSettingsContext(shortcode="0854")),
    )


def test_private_cardinality() -> None:
    cls = classes.plain(
        BIBLIO.cls("Book"),
        label=LABEL,
        cardinalities=[cardinalities.one(BIBLIO.prop("title"), visibility=Visibility.PRIVATE)],
    )
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the private cardinality of biblio:title", BIBLIO.cls("Book")),
    )


def test_private_file_visibility() -> None:
    cls = classes.document(BIBLIO.cls("Scan"), label=LABEL, file_visibility=FileVisibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the file visibility PRIVATE", BIBLIO.cls("Scan")),
    )


def test_a_private_class_with_a_file_is_supported() -> None:
    cls = classes.audio(BIBLIO.cls("Song"), label=LABEL, visibility=Visibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == ()


def test_part_of_is_supported() -> None:
    part_of = classes.part_of(target=BIBLIO.cls("Book"))
    cls = classes.image(BIBLIO.cls("Page"), label=LABEL, part_of=part_of)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == ()
