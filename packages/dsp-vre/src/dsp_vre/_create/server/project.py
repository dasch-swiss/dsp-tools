import logging
from typing import Any

from dsp_vre._create.exceptions import UnableToCreateProjectError
from dsp_vre._create.models.parsed_project import ParsedProjectMetadata
from dsp_vre._create.models.server_project_info import ProjectCreated
from dsp_vre._create.models.server_project_info import ProjectExists
from dsp_vre._create.serialisation.project import serialise_project
from dsp_vre.clients import AuthenticationClient
from dsp_vre.clients import LegalInfoClient
from dsp_vre.clients import LegalInfoClientLive
from dsp_vre.clients import ProjectClient
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.clients.request_utils import is_server_error

logger = logging.getLogger(__name__)


def create_project(project: ParsedProjectMetadata, auth: AuthenticationClient) -> ProjectCreated | ProjectExists:
    client = ProjectClientLive(auth.server, auth)
    try:
        project_iri = client.get_project_iri(project.shortcode)
        logger.debug("A project with the shortcode exists on the server.")
        return ProjectExists(iri=project_iri)
    except ProjectNotFoundError:
        logger.debug("No project with the shortcode exists. Continuing creating the project.")
        project_iri = _create_project_on_server(project, client)
        legal_info_client = LegalInfoClientLive(auth.server, project.shortcode, auth)
        _set_resource_side_legal_info(project, legal_info_client)
        return ProjectCreated(iri=project_iri)


def _set_resource_side_legal_info(project: ParsedProjectMetadata, client: LegalInfoClient) -> None:
    if not any([project.data_license, project.data_copyright_holder, project.default_data_authorship]):
        return
    legal_info: dict[str, Any] = {
        "dataLicense": project.data_license,
        "dataCopyrightHolder": project.data_copyright_holder,
        "defaultDataAuthorship": project.default_data_authorship,
    }
    client.set_resource_side_legal_info(legal_info)


def _create_project_on_server(project: ParsedProjectMetadata, client: ProjectClient) -> str:
    info_str = f"Creating project '{project.shortname}' ({project.shortcode})"
    logger.debug(info_str)
    serialised = serialise_project(project)
    result = client.post_new_project(serialised)
    if isinstance(result, str):
        return result
    if is_server_error(result.status_code):
        msg = "Due to a server error it was not possible to create the project. "
    else:
        msg = "Unable to create project."
    raise UnableToCreateProjectError(
        msg + f"\nOriginal response code: {result.status_code}\nOriginal response message: {result.text}"
    )
