from collections.abc import Iterator
from unittest.mock import Mock
from unittest.mock import patch

import pytest

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.create.create_on_server.project import EXIT_CODE_PROJECT_ALREADY_EXISTS
from dsp_tools.commands.create.exceptions import UnableToCreateProjectError
from dsp_tools.commands.create.models.parsed_project import ParsedProject
from dsp_tools.commands.create.models.parsed_project import ParsedProjectMetadata
from dsp_tools.commands.create.new_create import _execute_create
from dsp_vre import texts
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problem_types import RejectedByServer
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Result
from dsp_vre.models.results import Success
from dsp_vre.project import projects

MODULE = "dsp_tools.commands.create.new_create"
PROMPT_TARGET = "dsp_tools.commands.create.create_on_server.project.prompt_until_valid_answer"
CREDS = ServerCredentials(user="root@example.com", password="test", server="http://localhost:3333")
CONTEXT = ProjectContext(shortcode="9999")
SUCCESS = Success(created=(CreatedItem(context=CONTEXT, iri="http://rdfh.ch/projects/9999"),))
ALREADY_EXISTS = Failure(problems=(ProblemDetails(detail=AlreadyExists(), context=CONTEXT),))
REJECTED = Failure(
    problems=(
        ProblemDetails(detail=RejectedByServer(reason="first"), context=CONTEXT),
        ProblemDetails(detail=RejectedByServer(reason="second"), context=CONTEXT),
    )
)


@pytest.fixture
def parsed_project() -> ParsedProject:
    metadata = ParsedProjectMetadata(
        shortcode="9999",
        shortname="test-project",
        longname="Test Project",
        descriptions={"en": "English", "de": "Deutsch"},
        keywords=["one", "two"],
        enabled_licenses=[],
        data_license=None,
        data_copyright_holder=None,
        default_data_authorship=[],
    )
    return Mock(spec=ParsedProject, project_metadata=metadata)


@pytest.fixture
def create_project_mock() -> Iterator[Mock]:
    with patch(f"{MODULE}.get_session"), patch(f"{MODULE}.create_project") as mock:
        yield mock


def _run(create_project_mock: Mock, result: Result, parsed_project: ParsedProject, exit_if_exists: bool) -> bool:
    create_project_mock.return_value = result
    return _execute_create(parsed_project, CREDS, exit_if_exists)


def test_success_returns_true(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    assert _run(create_project_mock, SUCCESS, parsed_project, exit_if_exists=False) is True


def test_the_project_has_the_metadata(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    _run(create_project_mock, SUCCESS, parsed_project, exit_if_exists=False)
    expected = projects.project(
        shortcode="9999",
        shortname="test-project",
        longname="Test Project",
        description=texts.description(en="English", de="Deutsch"),
        keywords=["one", "two"],
    )
    assert create_project_mock.call_args.kwargs["project"] == expected


def test_already_exists_with_exit_if_exists_exits(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    with pytest.raises(SystemExit) as exit_info:
        _run(create_project_mock, ALREADY_EXISTS, parsed_project, exit_if_exists=True)
    assert exit_info.value.code == EXIT_CODE_PROJECT_ALREADY_EXISTS


def test_already_exists_and_the_user_aborts(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    with patch(PROMPT_TARGET, return_value="n"), pytest.raises(SystemExit) as exit_info:
        _run(create_project_mock, ALREADY_EXISTS, parsed_project, exit_if_exists=False)
    assert exit_info.value.code == 1


def test_already_exists_and_the_user_continues(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    with patch(PROMPT_TARGET, return_value="y"):
        assert _run(create_project_mock, ALREADY_EXISTS, parsed_project, exit_if_exists=False) is True


def test_already_exists_is_found_after_another_problem(
    create_project_mock: Mock, parsed_project: ParsedProject
) -> None:
    result = Failure(problems=(*REJECTED.problems, *ALREADY_EXISTS.problems))
    with pytest.raises(SystemExit):
        _run(create_project_mock, result, parsed_project, exit_if_exists=True)


def test_another_problem_raises_with_all_problems(create_project_mock: Mock, parsed_project: ParsedProject) -> None:
    with pytest.raises(UnableToCreateProjectError) as error_info:
        _run(create_project_mock, REJECTED, parsed_project, exit_if_exists=False)
    assert "first" in str(error_info.value)
    assert "second" in str(error_info.value)
