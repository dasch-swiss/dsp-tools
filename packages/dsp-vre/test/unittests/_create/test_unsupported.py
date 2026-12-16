from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre._data_model import cardinalities
from dsp_vre._data_model import classes
from dsp_vre._data_model import compound_objects
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import Context
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.problem_types import NotSupportedYet
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Label
from dsp_vre._names import names
from dsp_vre._permissions import memberships
from dsp_vre._permissions import project_permissions
from dsp_vre._permissions import users
from dsp_vre._permissions.models.users import ProjectRole
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility

BIBLIO = names("biblio")
LABEL = Label(en="Label")


def _problem(feature: str, context: Context) -> ProblemDetails[NotSupportedYet]:
    return ProblemDetails(detail=NotSupportedYet(feature=feature), context=context)


def test_supported_input_has_no_problems() -> None:
    project_input = ProjectInput(
        shortcode="0854",
        permission_settings=project_permissions.permission_settings(visibility=Visibility.PRIVATE),
        classes=(
            classes.image_class(BIBLIO.cls("Photo"), label=LABEL, file_visibility=FileVisibility.LIMITED_VIEW),
            classes.plain_class(BIBLIO.cls("Diary"), label=LABEL, visibility=Visibility.PRIVATE),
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


def test_private_cardinality() -> None:
    cls = classes.plain_class(
        BIBLIO.cls("Book"),
        label=LABEL,
        cardinalities=[cardinalities.one_cardinality(BIBLIO.prop("title"), visibility=Visibility.PRIVATE)],
    )
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the private cardinality of biblio:title", BIBLIO.cls("Book")),
    )


def test_private_file_visibility() -> None:
    cls = classes.document_class(BIBLIO.cls("Scan"), label=LABEL, file_visibility=FileVisibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the file visibility PRIVATE", BIBLIO.cls("Scan")),
    )


def test_a_private_class_with_a_file_is_supported() -> None:
    cls = classes.audio_class(BIBLIO.cls("Song"), label=LABEL, visibility=Visibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == ()


def test_part_of_is_supported() -> None:
    part_of = compound_objects.part_of(target=BIBLIO.cls("Book"))
    cls = classes.image_class(BIBLIO.cls("Page"), label=LABEL, part_of=part_of)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == ()
