"""Read the project and its items from the server, for the validation and for the skipped items."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any

import regex
from rdflib import OWL
from rdflib import RDF
from rdflib import RDFS
from rdflib import Graph
from rdflib import URIRef

from dsp_vre._create._rdf import KNORA_API_PREFIX
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.exceptions import ProjectOntologyNotFoundError
from dsp_vre.clients.group_user_clients_live import GroupClientLive
from dsp_vre.clients.list_client_live import ListGetClientLive
from dsp_vre.clients.ontology_get_client_live import OntologyGetClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre.clients.list_client import ListInfo
    from dsp_vre.models.session import Session

_DSP_NAME = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2#(.+)$")
_DATA_MODEL = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2$")


def read_project_iri(session: Session, shortcode: str) -> str | Failure:
    """A project that does not exist and a server error are a `Failure`."""
    try:
        return ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
    except ProjectNotFoundError:
        return Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode=shortcode)),))
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))


def read_groups(session: Session, project_iri: str) -> ExistingItems:
    all_groups = GroupClientLive(session.server, session.authentication).get_all_groups()
    return ExistingItems(groups=group_names(all_groups, project_iri))


def read_controlled_vocabularies(session: Session, shortcode: str) -> ExistingItems:
    lists, nodes = list_and_node_names(ListGetClientLive(session.server, shortcode).get_all_lists_and_nodes())
    return ExistingItems(controlled_vocabularies=lists, node_names=nodes)


def read_data_models(session: Session, shortcode: str) -> ExistingItems:
    """With the controlled vocabularies, because the properties refer to them."""
    vocabularies = read_controlled_vocabularies(session, shortcode)
    return replace(
        parse_ontologies(_read_ontologies(session.server, shortcode)),
        controlled_vocabularies=vocabularies.controlled_vocabularies,
        node_names=vocabularies.node_names,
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
    data_models = frozenset(_data_model(str(iri)) for iri in graph.subjects(RDF.type, OWL.Ontology))
    supers = {
        cls: [s for s in graph.objects(cls, RDFS.subClassOf) if isinstance(s, URIRef)]
        for cls in graph.subjects(RDF.type, OWL.Class)
        if isinstance(cls, URIRef) and _DSP_NAME.search(str(cls))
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


def _data_model(ontology_iri: str) -> str:
    found = _DATA_MODEL.search(ontology_iri)
    return found.group(1) if found else ""


def _class_names(iris: Iterable[URIRef]) -> frozenset[ClassName]:
    return frozenset(ClassName(data_model=d, name=n) for d, n in _split(iris))


def _property_names(iris: Iterable[URIRef]) -> frozenset[PropertyName]:
    return frozenset(PropertyName(data_model=d, name=n) for d, n in _split(iris))


def _split(iris: Iterable[URIRef]) -> list[tuple[str, str]]:
    """The data model and the name of each IRI of a project ontology. Other IRIs are left out."""
    return [(found.group(1), found.group(2)) for iri in iris if (found := _DSP_NAME.search(str(iri)))]


def list_and_node_names(lists: Iterable[ListInfo]) -> tuple[frozenset[str], frozenset[str]]:
    """The names of the controlled vocabularies, and the names of all their nodes on all levels."""
    vocabularies = [lst.listinfo["name"] for lst in lists]
    nodes = [name for lst in lists for name in _node_names(lst.children)]
    return frozenset(vocabularies), frozenset(nodes)


def _node_names(nodes: list[dict[str, Any]]) -> list[str]:
    return [name for node in nodes for name in [node["name"], *_node_names(node.get("children", []))]]


def group_names(all_groups: Iterable[dict[str, Any]], project_iri: str) -> frozenset[str]:
    return frozenset(group["name"] for group in all_groups if group["project"]["id"] == project_iri)
