import logging
from collections.abc import Callable
from http import HTTPStatus

import regex
from rdflib import Literal
from rdflib import URIRef

from dsp_vre._create._iris import from_dsp_iri_to_prefixed_iri
from dsp_vre._create.exceptions import UnreachableCodeError
from dsp_vre._create.models.create_problems import CollectedProblems
from dsp_vre._create.models.create_problems import CreateProblem
from dsp_vre._create.models.create_problems import UploadProblem
from dsp_vre._create.models.create_problems import UploadProblemType
from dsp_vre._create.models.parsed_ontology import ParsedClassCardinalities
from dsp_vre._create.models.parsed_ontology import ParsedOntology
from dsp_vre._create.models.parsed_ontology import ParsedPropertyCardinality
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._create.serialisation.ontology import serialise_cardinality_graph_for_request
from dsp_vre._create.server.progress import ignore_progress
from dsp_vre.clients import OntologyCreateClient
from dsp_vre.clients.request_utils import ResponseCodeAndText
from dsp_vre.clients.request_utils import log_and_warn_unexpected_non_ok_response

logger = logging.getLogger(__name__)


def add_all_cardinalities(
    ontologies: list[ParsedOntology],
    project_iri_lookup: ProjectIriLookup,
    created_iris: CreatedIriCollection,
    onto_client: OntologyCreateClient,
    on_item_done: Callable[[], None] = ignore_progress,
) -> CollectedProblems | None:
    all_problems = []
    for onto in ontologies:
        onto_iri = project_iri_lookup.onto_iris.get(onto.name)
        # we do not inform about onto failures here, as it will have been done upstream
        if onto_iri:
            last_mod_date = onto_client.get_last_modification_date(project_iri_lookup.project_iri, onto_iri)
            problems = _add_all_cardinalities_for_one_onto(
                cardinalities=onto.cardinalities,
                onto_iri=URIRef(onto_iri),
                last_modification_date=last_mod_date,
                onto_client=onto_client,
                created_iris=created_iris,
                on_item_done=on_item_done,
            )
            all_problems.extend(problems)
    if all_problems:
        return CollectedProblems("    While adding cardinalities the following problems occurred:", all_problems)
    return None


def _add_all_cardinalities_for_one_onto(
    cardinalities: list[ParsedClassCardinalities],
    onto_iri: URIRef,
    last_modification_date: Literal,
    onto_client: OntologyCreateClient,
    created_iris: CreatedIriCollection,
    on_item_done: Callable[[], None] = ignore_progress,
) -> list[CreateProblem]:
    problems: list[CreateProblem] = []
    for c in cardinalities:
        # we do not inform about classes failures here, as it will have been done upstream
        if c.class_iri in created_iris.created_classes:
            last_modification_date, creation_problems = _add_cardinalities_for_one_class(
                resource_card=c,
                onto_iri=onto_iri,
                last_modification_date=last_modification_date,
                onto_client=onto_client,
                successful_props=created_iris.created_properties,
            )
            problems.extend(creation_problems)
        else:
            logger.warning(f"CARDINALITY: Class '{c.class_iri}' not in successes, no cardinalities added.")
        on_item_done()
    return problems


def _add_cardinalities_for_one_class(
    resource_card: ParsedClassCardinalities,
    onto_iri: URIRef,
    last_modification_date: Literal,
    onto_client: OntologyCreateClient,
    successful_props: set[str],
) -> tuple[Literal, list[UploadProblem]]:
    res_iri = URIRef(resource_card.class_iri)
    problems = []
    for one_card in resource_card.cards:
        if one_card.propname not in successful_props:
            prefixed_cls = from_dsp_iri_to_prefixed_iri(resource_card.class_iri)
            pair = f"{prefixed_cls} / {from_dsp_iri_to_prefixed_iri(one_card.propname)}"
            problems.append(UploadProblem(pair, UploadProblemType.CARDINALITY_PROPERTY_NOT_FOUND))
            continue
        last_modification_date, problem = _add_one_cardinality(
            one_card, res_iri, onto_iri, last_modification_date, onto_client
        )
        if problem:
            problems.append(problem)
    return last_modification_date, problems


def _add_one_cardinality(
    card: ParsedPropertyCardinality,
    res_iri: URIRef,
    onto_iri: URIRef,
    last_modification_date: Literal,
    onto_client: OntologyCreateClient,
) -> tuple[Literal, UploadProblem | None]:
    card_serialised = serialise_cardinality_graph_for_request(card, res_iri, onto_iri, last_modification_date)
    result = onto_client.post_resource_cardinalities(card_serialised)
    match result:
        case Literal():
            return result, None
        case ResponseCodeAndText():
            return last_modification_date, _create_user_problem_message(str(res_iri), card.propname, result)
        case _:
            raise UnreachableCodeError()


def _create_user_problem_message(res_iri: str, propname: str, response: ResponseCodeAndText) -> UploadProblem | None:
    if response.status_code == HTTPStatus.BAD_REQUEST:
        prefixed_cls = from_dsp_iri_to_prefixed_iri(res_iri)
        prefixed_prop = from_dsp_iri_to_prefixed_iri(propname)
        wrong_subject_constraint = (
            r"Class .+ has a cardinality for property .+ but is not a subclass of that property's .+v2#subjectType"
        )
        if regex.search(wrong_subject_constraint, response.text):
            problem_type = UploadProblemType.CARDINALITY_WITH_WRONG_SUBJECT_CONSTRAINT
        else:
            problem_type = UploadProblemType.CARDINALITY_COULD_NOT_BE_ADDED
        return UploadProblem(f"{prefixed_cls} / {prefixed_prop}", problem_type)
    else:
        log_and_warn_unexpected_non_ok_response(response.status_code, response.text)
        return None
