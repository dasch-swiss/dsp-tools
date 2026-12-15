import sys

from loguru import logger

from dsp_tools.commands.create.exceptions import UnableToCreateProjectError
from dsp_tools.commands.create.models.parsed_project import ParsedProjectMetadata
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.setup.ansi_colors import BACKGROUND_BOLD_YELLOW
from dsp_tools.setup.ansi_colors import BOLD_RED
from dsp_tools.setup.ansi_colors import RESET_TO_DEFAULT
from dsp_tools.utils.dsp_vre.progress import progress_display
from dsp_tools.utils.interactive import prompt_until_valid_answer
from dsp_vre import texts
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.project import projects
from dsp_vre.project.operations import create_project

EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


def create_project(project_metadata: ParsedProjectMetadata, session: Session, exit_if_exists: bool) -> None:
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


def _exit_if_create_should_not_continue(shortcode: str, exit_if_exists: bool) -> None:
    if exit_if_exists:
        msg = (
            "The project already exists on the server and the flag '--exit-if-exists' was set. "
            f"The process is aborted without further uploads (exit code {EXIT_CODE_PROJECT_ALREADY_EXISTS})."
        )
        logger.info(msg)
        print(BACKGROUND_BOLD_YELLOW + msg + RESET_TO_DEFAULT)
        sys.exit(EXIT_CODE_PROJECT_ALREADY_EXISTS)

    msg = (
        f"A project with the shortcode '{shortcode}' already exists on the server. "
        f"Do you wish to continue uploading additional information? [y/n] "
    )
    logger.debug(msg)
    resp = prompt_until_valid_answer(
        prompt=BOLD_RED + msg + RESET_TO_DEFAULT,
        valid_answers=["y", "n"],
        non_interactive_answer="y",
        non_interactive_notice=BOLD_RED
        + msg
        + "Continuing (non-interactive session). Use '--exit-if-exists' to abort instead."
        + RESET_TO_DEFAULT,
    )
    if resp == "n":
        logger.debug("Response 'n' abort command.")
        sys.exit(1)
