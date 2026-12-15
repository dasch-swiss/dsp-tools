from pathlib import Path

from loguru import logger

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.create.admin_account_check import check_dsp_admin_account_exists
from dsp_tools.commands.create.communicate_problems import print_all_problem_collections
from dsp_tools.commands.create.communicate_problems import print_msg_str_for_potential_problematic_circles
from dsp_tools.commands.create.create_on_server.project import _exit_if_create_should_not_continue
from dsp_tools.commands.create.exceptions import UnableToCreateProjectError
from dsp_tools.commands.create.hide_data_check import check_hide_data_on_test_allowed
from dsp_tools.commands.create.models.parsed_project import ParsedProject
from dsp_tools.commands.create.models.parsed_project import ParsedProjectMetadata
from dsp_tools.commands.create.project_validate import parse_and_validate_project
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.setup.ansi_colors import BOLD_GREEN
from dsp_tools.setup.ansi_colors import RESET_TO_DEFAULT
from dsp_tools.setup.dotenv import read_dotenv_if_exists
from dsp_tools.utils.dsp_vre.connection import get_session
from dsp_tools.utils.dsp_vre.progress import progress_display
from dsp_vre import texts
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.project import projects
from dsp_vre.project.operations import create_project

read_dotenv_if_exists()


def create(project_file: Path, creds: ServerCredentials, exit_if_exists: bool) -> bool:
    parsing_result, potential_circles = parse_and_validate_project(project_file, creds.server)
    if potential_circles:
        print_msg_str_for_potential_problematic_circles(potential_circles)

    match parsing_result:
        case ParsedProject():
            check_hide_data_on_test_allowed(parsing_result.permissions, creds.server)
            check_dsp_admin_account_exists(parsing_result, creds.server)
            return _execute_create(parsing_result, creds, exit_if_exists)
        case list():
            print_all_problem_collections(parsing_result)
            return False
        case _:
            raise UnreachableCodeError("Unreachable result of project parsing.")


def _execute_create(parsed_project: ParsedProject, creds: ServerCredentials, exit_if_exists: bool) -> bool:
    session = get_session(creds)

    msg = "JSON project file is syntactically correct and passed validation."
    print(BOLD_GREEN + f"    {msg}" + RESET_TO_DEFAULT)
    logger.info(msg)

    _create_project(parsed_project.project_metadata, session, exit_if_exists)
    return True


def _create_project(project_metadata: ParsedProjectMetadata, session: Session, exit_if_exists: bool) -> None:
    project_description = texts.description(
        en=project_metadata.descriptions.get("en"),
        de=project_metadata.descriptions.get("de"),
        fr=project_metadata.descriptions.get("fr"),
        it=project_metadata.descriptions.get("it"),
        rm=project_metadata.descriptions.get("rm"),
    )
    vre_project = projects.project(
        shortcode=project_metadata.shortcode,
        shortname=project_metadata.shortname,
        longname=project_metadata.longname,
        description=project_description,
        keywords=project_metadata.keywords,
    )

    with progress_display() as (on_progress, show_result):
        creation_result = create_project(session, project=vre_project, on_progress=on_progress)
        show_result(creation_result)

    match creation_result:
        case Success():
            return
        case Failure():
            if any(isinstance(x.detail, AlreadyExists) for x in creation_result.problems):
                _exit_if_create_should_not_continue(project_metadata.shortcode, exit_if_exists)
            else:
                raise UnableToCreateProjectError(f"Unable to create project:\n{creation_result.to_string()}")
        case _:
            raise UnreachableCodeError(f"Unexpected result of the project creation: {creation_result}")
