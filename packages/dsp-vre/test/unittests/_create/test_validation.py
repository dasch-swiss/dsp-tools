from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre._create.validation import RunInput
from dsp_vre._create.validation import validation_problems
from dsp_vre.data_model import classes
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problem_types import DataLicenseNotEnabled
from dsp_vre.models.problem_types import InvalidShortcode
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problem_types import NotSupportedYet
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.names import names
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import License

PROJECT = projects.project(
    shortcode="0854", shortname="daschland", longname="Daschland", descriptions=Descriptions(en="A project")
)
CONTEXT = ProjectContext(shortcode="0854")
NEW_PROJECT = ProjectOnServer(project_iri=None, existing=ExistingItems())
EXISTING_PROJECT = ProjectOnServer(project_iri="http://rdfh.ch/projects/0854", existing=ExistingItems())


def _set_up() -> RunInput:
    return RunInput(project=PROJECT, project_input=ProjectInput(shortcode="0854"))


def _add(project_input: ProjectInput | None = None) -> RunInput:
    return RunInput(project=None, project_input=project_input or ProjectInput(shortcode="0854"))


def test_a_new_project_without_problems() -> None:
    assert validation_problems(_set_up(), NEW_PROJECT) == ()


def test_set_up_of_a_project_that_exists() -> None:
    assert validation_problems(_set_up(), EXISTING_PROJECT) == (
        ProblemDetails(detail=AlreadyExists(), context=CONTEXT),
    )


def test_add_to_a_project_that_does_not_exist() -> None:
    assert validation_problems(_add(), NEW_PROJECT) == (ProblemDetails(detail=NotFound(), context=CONTEXT),)


def test_add_to_a_project_that_exists() -> None:
    assert validation_problems(_add(), EXISTING_PROJECT) == ()


def test_the_problems_of_the_project_and_its_legal_settings() -> None:
    run = RunInput(
        project=projects.project(
            shortcode="xyz", shortname="daschland", longname="Daschland", descriptions=Descriptions(en="A project")
        ),
        legal_settings=legal.settings(enabled_media_licenses=[License.CC_BY_4_0], data_license=License.BORIS),
        project_input=ProjectInput(shortcode="xyz"),
    )
    assert validation_problems(run, NEW_PROJECT) == (
        ProblemDetails(detail=InvalidShortcode(shortcode="xyz"), context=ProjectContext(shortcode="xyz")),
        ProblemDetails(
            detail=DataLicenseNotEnabled(data_license=License.BORIS), context=LegalSettingsContext(shortcode="xyz")
        ),
    )


def test_the_problems_of_an_item_across_items_and_of_unsupported_features() -> None:
    book = classes.plain(names("biblio").cls("Book"), labels=Labels())
    project_input = ProjectInput(
        shortcode="0854",
        classes=(book,),
        permission_settings=project_permissions.settings(restricted_view=restricted_view.watermark()),
    )
    problems = validation_problems(_add(project_input), EXISTING_PROJECT)
    assert ProblemDetails(detail=MissingLanguage(field="labels"), context=book.name) in problems
    assert (
        ProblemDetails(
            detail=NotSupportedYet(feature="a restricted view"), context=PermissionSettingsContext(shortcode="0854")
        )
        in problems
    )
