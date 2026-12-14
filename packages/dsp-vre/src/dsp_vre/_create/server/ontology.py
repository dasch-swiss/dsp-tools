import logging
import time
from collections.abc import Callable

from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import CreateProblem
from dsp_vre._create.models.create_problems import UploadProblem
from dsp_vre._create.models.create_problems import UploadProblemType
from dsp_vre._create.models.parsed_ontology import ParsedOntology
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._create.serialisation.ontology import serialise_ontology_graph_for_request
from dsp_vre._create.server.onto_utils import get_project_iri_lookup
from dsp_vre._create.server.progress import ignore_progress
from dsp_vre.clients import OntologyCreateClient
from dsp_vre.clients.request_utils import ResponseCodeAndText
from dsp_vre.clients.request_utils import should_retry_request

logger = logging.getLogger(__name__)


def create_new_ontologies(
    ontologies: list[ParsedOntology],
    project_iri: str,
    shortcode: str,
    client: OntologyCreateClient,
    on_item_done: Callable[[], None] = ignore_progress,
) -> tuple[ProjectIriLookup, CollectedProblems | None]:
    project_iri_lookup = get_project_iri_lookup(client.server, shortcode, project_iri)
    new_ontologies = []
    for parsed_onto in ontologies:
        if project_iri_lookup.does_onto_exist(parsed_onto.name):
            on_item_done()
        else:
            new_ontologies.append(parsed_onto)
    if not new_ontologies:
        if len(ontologies) > 0:
            msg = (
                "No new ontologies were found in the project. "
                "All ontologies already exist on the server. Continuing adding information to the ontologies."
            )
            logger.info(msg)
        return project_iri_lookup, None
    return create_all_ontologies(new_ontologies, project_iri_lookup, client, on_item_done)


def create_all_ontologies(
    ontologies: list[ParsedOntology],
    project_iri_lookup: ProjectIriLookup,
    client: OntologyCreateClient,
    on_item_done: Callable[[], None] = ignore_progress,
) -> tuple[ProjectIriLookup, CollectedProblems | None]:
    logger.debug("Creating ontologies")
    problems: list[CreateProblem] = []
    for o in ontologies:
        result = _create_one_ontology(o, project_iri_lookup.project_iri, client)
        if isinstance(result, UploadProblem):
            problems.append(result)
        else:
            project_iri_lookup.add_onto(o.name, result)
        on_item_done()
    if problems:
        return project_iri_lookup, CollectedProblems(
            "    While creating ontologies the following problems occurred:", problems
        )
    return project_iri_lookup, None


def _create_one_ontology(
    onto: ParsedOntology,
    project_iri: str,
    client: OntologyCreateClient,
) -> UploadProblem | str:
    serialised = serialise_ontology_graph_for_request(onto, project_iri)
    result = client.post_new_ontology(serialised)
    if isinstance(result, ResponseCodeAndText):
        if should_retry_request(result):
            time.sleep(5)
            result = client.post_new_ontology(serialised)
        if isinstance(result, ResponseCodeAndText):
            return UploadProblem(onto.name, f"{UploadProblemType.ONTOLOGY_COULD_NOT_BE_CREATED} {result.text}")
    return result
