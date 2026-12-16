from pathlib import Path

from loguru import logger

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.commands.create.admin_account_check import check_dsp_admin_account_exists
from dsp_tools.commands.create.communicate_problems import print_all_problem_collections
from dsp_tools.commands.create.communicate_problems import print_msg_str_for_potential_problematic_circles
from dsp_tools.commands.create.create_on_server.project import create_project
from dsp_tools.commands.create.hide_data_check import check_hide_data_on_test_allowed
from dsp_tools.commands.create.models.parsed_ontology import ParsedOntology
from dsp_tools.commands.create.models.parsed_project import ParsedGroup
from dsp_tools.commands.create.models.parsed_project import ParsedList
from dsp_tools.commands.create.models.parsed_project import ParsedProject
from dsp_tools.commands.create.models.parsed_project import ParsedProjectMetadata
from dsp_tools.commands.create.models.parsed_project import ParsedUser
from dsp_tools.commands.create.models.parsed_project import ParsedUserMemberShipInfo
from dsp_tools.commands.create.project_validate import parse_and_validate_project
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.setup.ansi_colors import BOLD_GREEN
from dsp_tools.setup.ansi_colors import RESET_TO_DEFAULT
from dsp_tools.setup.dotenv import read_dotenv_if_exists
from dsp_tools.utils.dsp_vre.connection import get_session
from dsp_vre import vre_controlled_vocabularies
from dsp_vre import vre_data_model
from dsp_vre import vre_permissions
from dsp_vre import vre_project, vre_texts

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
    
    project = _reformat_project(parsed_project.project_metadata)
    create_project(project, session, exit_if_exists)

    # TODO: legal settings

    # TODO: groups, users, memberships

    # TODO: lists

    # TODO: ontologies (are DOAP there? check)

    return True


def _reformat_project(project_metadata: ParsedProjectMetadata) -> vre_project.Project:
    project_description = vre_texts.description(
        en=project_metadata.descriptions.get("en"),
        de=project_metadata.descriptions.get("de"),
        fr=project_metadata.descriptions.get("fr"),
        it=project_metadata.descriptions.get("it"),
        rm=project_metadata.descriptions.get("rm"),
    )
    return vre_project.project(
        shortcode=project_metadata.shortcode,
        shortname=project_metadata.shortname,
        longname=project_metadata.longname,
        description=project_description,
        keywords=project_metadata.keywords,
    )



def _refomat_legal_settings(parsed_metadata: ParsedProjectMetadata) -> vre_project.ProjectLegalSettings:
    pass


def _reformat_groups(parsed_group: list[ParsedGroup]) -> list[vre_permissions.Group]:
    pass


def _reformat_users(parsed_users: list[ParsedUser]) -> list[vre_permissions.User]:
    pass


def _reformat_memberships(
    parsed_memberships: list[ParsedUserMemberShipInfo],
) -> list[vre_permissions.ProjectMembership]:
    pass


def _reformat_controlled_vocabulary(
    parsed_lists: list[ParsedList],
) -> list[vre_controlled_vocabularies.ControlledVocabulary]:
    pass


def _reformat_ontology(parsed_ontologies: list[ParsedOntology]) -> list[vre_data_model.DataModel]:
    pass
