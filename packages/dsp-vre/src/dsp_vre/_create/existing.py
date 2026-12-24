"""Read the project and its items from the server, for the validation and for the skipped items."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from rdflib import OWL
from rdflib import RDF
from rdflib import RDFS
from rdflib import Graph
from rdflib import URIRef

from dsp_vre._constants import KNORA_API_PREFIX
from dsp_vre._iris import data_model_of_ontology
from dsp_vre._iris import split_project_iri
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._models.problem_types import ProjectNotFound
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import SummaryFailure
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.exceptions import ProjectOntologyNotFoundError
from dsp_vre.clients.list_client_live import ListGetClientLive
from dsp_vre.clients.ontology_get_client_live import OntologyGetClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre._models.session import Session


def read_project_iri(session: Session, shortcode: str) -> str | SummaryFailure:
    """A project that does not exist and a server error are a `SummaryFailure`."""
    try:
        return ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
    except ProjectNotFoundError:
        return SummaryFailure(
            problems=(ProblemDetails(detail=ProjectNotFound(), context=ProjectContext(shortcode=shortcode)),)
        )
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))


def read_data_models(session: Session, shortcode: str) -> ExistingItems:
    """With the controlled vocabularies, because the properties refer to them."""
    vocabularies = ListGetClientLive(session.server, shortcode).get_all_list_iris_and_names()
    return replace(
        parse_ontologies(_read_ontologies(session.server, shortcode)),
        controlled_vocabularies=frozenset(vocabularies),
    )


def _read_ontologies(server: str, shortcode: str) -> list[str]:
    try:
        ontologies, _ = OntologyGetClientLive(server, shortcode).get_ontologies()
    except ProjectOntologyNotFoundError:
        return []
    return ontologies


def parse_ontologies(ontologies: Iterable[str]) -> ExistingItems:
    """The data models, the classes and the properties of the ontologies in Turtle."""
    graph = Graph()
    for ontology in ontologies:
        graph.parse(data=ontology, format="ttl")
    data_models = frozenset(data_model_of_ontology(str(iri)) for iri in graph.subjects(RDF.type, OWL.Ontology))
    supers = {
        cls: [s for s in graph.objects(cls, RDFS.subClassOf) if isinstance(s, URIRef)]
        for cls in graph.subjects(RDF.type, OWL.Class)
        if isinstance(cls, URIRef) and split_project_iri(str(cls))
    }
    with_file = {cls for cls in supers if _has_file(cls, supers)}
    property_iris = {*graph.subjects(RDF.type, OWL.ObjectProperty), *graph.subjects(RDF.type, OWL.DatatypeProperty)}
    return ExistingItems(
        data_models=data_models - {""},
        plain_classes=_class_names(c for c in supers if c not in with_file),
        classes_with_file=_class_names(with_file),
        properties=_property_names(p for p in property_iris if isinstance(p, URIRef)),
    )


def _has_file(cls: URIRef, supers: dict[URIRef, list[URIRef]]) -> bool:
    """A class has a file if it inherits from a representation of knora-api, directly or not."""
    seen: set[URIRef] = set()
    to_visit = [cls]
    while to_visit:
        current = to_visit.pop()
        if current in seen:
            continue
        seen.add(current)
        iri = str(current)
        if iri.startswith(KNORA_API_PREFIX) and iri.endswith("Representation"):
            return True
        to_visit.extend(supers.get(current, []))
    return False


def _class_names(iris: Iterable[URIRef]) -> frozenset[ClassName]:
    return frozenset(ClassName(data_model=d, name=n) for d, n in _split(iris))


def _property_names(iris: Iterable[URIRef]) -> frozenset[PropertyName]:
    return frozenset(PropertyName(data_model=d, name=n) for d, n in _split(iris))


def _split(iris: Iterable[URIRef]) -> list[tuple[str, str]]:
    """The data model and the name of each IRI of a project ontology. Other IRIs are left out."""
    return [split for iri in iris if (split := split_project_iri(str(iri)))]
