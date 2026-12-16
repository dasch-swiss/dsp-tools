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
from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session
from dsp_vre import vre_texts

EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


def create_project(project: vre_project.Project, session: vre_session.Session, exit_if_exists: bool) -> None:
    with progress_display() as (on_progress, show_result):
        creation_result = vre_project.create_project(session, project=project, on_progress=on_progress)
        show_result(creation_result)

    match creation_result:
        case vre_results.Success():
            return
        case vre_results.Failure():
            if any(isinstance(x.detail, vre_results.AlreadyExists) for x in creation_result.problems):
                _exit_if_create_should_not_continue(project.shortcode, exit_if_exists)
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
