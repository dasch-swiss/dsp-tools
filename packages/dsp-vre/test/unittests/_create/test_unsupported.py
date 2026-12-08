from dsp_vre._create.unsupported import unsupported_problems
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.problem_types import NotSupportedYet
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Labels
from dsp_vre.names import names
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

BIBLIO = names("biblio")
LABELS = Labels(en="Label")


def _problem(feature: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=NotSupportedYet(feature=feature), context=context)


def test_supported_input_has_no_problems() -> None:
    project_input = ProjectInput(
        shortcode="0854",
        permission_settings=project_permissions.settings(visibility=Visibility.PRIVATE),
        classes=(
            classes.image(
                data_model="biblio", name="Photo", labels=LABELS, file_visibility=FileVisibility.LIMITED_VIEW
            ),
            classes.plain(data_model="biblio", name="Diary", labels=LABELS, visibility=Visibility.PRIVATE),
        ),
        memberships=(memberships.membership(username="jdoe", role=ProjectRole.WRITE),),
    )
    assert unsupported_problems(project_input) == ()


def test_read_role() -> None:
    project_input = ProjectInput(
        shortcode="0854", memberships=(memberships.membership(username="jdoe", role=ProjectRole.READ),)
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
        data_model="biblio",
        name="Book",
        labels=LABELS,
        cardinalities=[cardinalities.one(BIBLIO.prop("title"), visibility=Visibility.PRIVATE)],
    )
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the private cardinality of biblio:title", BIBLIO.cls("Book")),
    )


def test_private_file_visibility() -> None:
    cls = classes.document(data_model="biblio", name="Scan", labels=LABELS, file_visibility=FileVisibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("the file visibility PRIVATE", BIBLIO.cls("Scan")),
    )


def test_private_class_with_a_file() -> None:
    cls = classes.audio(data_model="biblio", name="Song", labels=LABELS, visibility=Visibility.PRIVATE)
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("a private class with a file", BIBLIO.cls("Song")),
    )


def test_part_of() -> None:
    cls = classes.image(data_model="biblio", name="Page", labels=LABELS, part_of=BIBLIO.cls("Book"))
    assert unsupported_problems(ProjectInput(shortcode="0854", classes=(cls,))) == (
        _problem("part_of", BIBLIO.cls("Page")),
    )
