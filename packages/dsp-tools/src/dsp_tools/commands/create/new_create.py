from pathlib import Path

from loguru import logger

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.create.admin_account_check import check_dsp_admin_account_exists
from dsp_tools.commands.create.communicate_problems import print_all_problem_collections
from dsp_tools.commands.create.communicate_problems import print_msg_str_for_potential_problematic_circles
from dsp_tools.commands.create.create_on_server.project import create_project
from dsp_tools.commands.create.hide_data_check import check_hide_data_on_test_allowed
from dsp_tools.commands.create.models.parsed_project import ParsedProject
from dsp_tools.commands.create.project_validate import parse_and_validate_project
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.setup.ansi_colors import BOLD_GREEN
from dsp_tools.setup.ansi_colors import RESET_TO_DEFAULT
from dsp_tools.setup.dotenv import read_dotenv_if_exists
from dsp_tools.utils.dsp_vre.connection import get_session

read_dotenv_if_exists()
EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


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

    create_project(parsed_project.project_metadata, session, exit_if_exists)


    # TODO: legal settings


    # TODO: groups, users, memberships

    # TODO: lists

    # TODO: ontologies (are DOAP there? check)

    return True
