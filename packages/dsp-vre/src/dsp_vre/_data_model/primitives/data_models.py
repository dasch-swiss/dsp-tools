"""The primitives that create one data model, and that read the data models of a project."""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from rdflib import OWL
from rdflib import RDF
from rdflib import RDFS
from rdflib import Graph
from rdflib import Literal
from rdflib import URIRef

from dsp_vre._constants import KNORA_API
from dsp_vre._constants import KNORA_API_PREFIX
from dsp_vre._constants import SALSAH_GUI
from dsp_vre._core.http import call
from dsp_vre._core.http import reading
from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import ABSENT
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import project_fields
from dsp_vre._core.refusals import refused_write
from dsp_vre._data_model.models.on_server import DataModelsOnServer
from dsp_vre._data_model.models.on_server import DataModelVersion
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._iris import data_model_of_ontology
from dsp_vre._iris import split_known_iri
from dsp_vre._iris import split_project_iri
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.contexts import DataModelContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre._project.primitives import project_or_read
from dsp_vre._serialisation import to_parsed
from dsp_vre._serialisation.models.project_iris import ProjectIris
from dsp_vre._serialisation.ontology import serialise_ontology_graph_for_request

if TYPE_CHECKING:
    from dsp_vre._core.models.answer import Answer
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.data_model import DataModel
    from dsp_vre._data_model.models.problems import DatedWriteProblem
    from dsp_vre._models.session import Session


def create_data_model(
    session: Session, shortcode: str, data_model: DataModel, *, project: ProjectHandle | None = None
) -> Result[InDataModel[Created], AlreadyExists | DatedWriteProblem]:
    """
    Create the data model, without classes and properties. Needs a project admin.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer has no version of the data model.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    context = data_model.as_context()
    payload = serialise_ontology_graph_for_request(to_parsed.parsed_data_model(data_model), found.value.iri)
    answer = call(session, "POST", "/v2/ontologies", payload=payload)
    iri = ProjectIris(server=session.server, shortcode=shortcode).data_model(data_model.name)
    if answer.ok:
        version = version_after_write(answer, session, shortcode, data_model.name)
        return Success(InDataModel(done=Created(context=context, iri=iri), version=version))

    def find_reason() -> AlreadyExists | NotFound | None:
        on_server = read_data_models(session, shortcode)
        if isinstance(on_server, Failure):
            return on_server.problem
        return AlreadyExists(context=context, iri=iri) if on_server.value.has(context) else None

    return refused_write(answer, context, find_reason, rejections=ABSENT, needs=RequiredRole.PROJECT_ADMIN)


def read_data_models(session: Session, shortcode: str) -> Result[DataModelsOnServer, NotFound]:
    """
    Read all data models of the project with their classes and properties. Needs no right.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: An answer is not valid.
    """
    fields = project_fields(session, shortcode)
    if isinstance(fields, Failure):
        return fields
    project = ProjectHandle(server=session.server, shortcode=shortcode, iri=fields.value.text("id"))
    graph = Graph()
    for iri in fields.value.texts("ontologies"):
        answer = known_answer(call(session, "GET", urlsplit(iri).path, headers={"Accept": "text/turtle"}))
        with reading("Turtle"):
            graph.parse(data=answer.body, format="ttl")
    supers = _super_classes(graph)
    with_file = {x for x in supers if _has_file(x, supers)}
    names = {iri: name for iri in supers if (name := _class_name(iri))}
    return Success(
        DataModelsOnServer(
            project=project,
            items=ExistingItems(
                data_models=_data_model_names(graph),
                plain_classes=frozenset(name for iri, name in names.items() if iri not in with_file),
                classes_with_file=frozenset(name for iri, name in names.items() if iri in with_file),
                properties=_property_names(graph),
            ),
            versions=_versions(graph, session, shortcode),
            positions={name: _own_positions(graph, iri) for iri, name in names.items()},
        )
    )


def version_or_read(
    session: Session,
    shortcode: str,
    data_model: str,
    *,
    version: DataModelVersion | None,
    project: ProjectHandle | None,
) -> Result[DataModelVersion, NotFound]:
    """
    The version that the caller of a primitive passed. Read it if there is none, or if it is of another data model.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer is not valid.
    """
    if version and (version.server, version.shortcode, version.data_model) == (session.server, shortcode, data_model):
        return Success(version)
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    headers = {"X-Knora-Accept-Project": found.value.iri}
    answer = known_answer(call(session, "GET", "/v2/ontologies/metadata", headers=headers))
    on_server = _versions(_json_ld(answer), session, shortcode).get(data_model)
    return Success(on_server) if on_server else Failure(NotFound(context=DataModelContext(data_model=data_model)))


def version_after_write(answer: Answer, session: Session, shortcode: str, data_model: str) -> DataModelVersion:
    """
    The version in the answer to a write into the data model.

    Raises:
        MalformedAnswerError: The answer is not valid, or it has no version of the data model.
    """
    version = _versions(_json_ld(answer), session, shortcode).get(data_model)
    if version is None:
        raise MalformedAnswerError(f"The answer of the server has no date of the last change of {data_model}.")
    return version


def _json_ld(answer: Answer) -> Graph:
    with reading("JSON-LD"):
        return Graph().parse(data=answer.body, format="json-ld")


def _versions(graph: Graph, session: Session, shortcode: str) -> dict[str, DataModelVersion]:
    return {
        name: DataModelVersion(server=session.server, shortcode=shortcode, data_model=name, last_modification_date=date)
        for iri, date in graph.subject_objects(KNORA_API.lastModificationDate)
        if (name := data_model_of_ontology(str(iri))) and isinstance(date, Literal)
    }


def _data_model_names(graph: Graph) -> frozenset[str]:
    names = (data_model_of_ontology(str(x)) for x in graph.subjects(RDF.type, OWL.Ontology))
    return frozenset(x for x in names if x)


def _super_classes(graph: Graph) -> dict[URIRef, list[URIRef]]:
    return {
        cls: [x for x in graph.objects(cls, RDFS.subClassOf) if isinstance(x, URIRef)]
        for cls in graph.subjects(RDF.type, OWL.Class)
        if isinstance(cls, URIRef)
    }


def _has_file(cls: URIRef, supers: dict[URIRef, list[URIRef]]) -> bool:
    """A class has a file if it inherits from a representation of knora-api, directly or not."""
    seen: set[URIRef] = set()
    to_visit = [cls]
    while to_visit:
        current = to_visit.pop()
        if current in seen:
            continue
        seen.add(current)
        if current.startswith(KNORA_API_PREFIX) and current.endswith("Representation"):
            return True
        to_visit.extend(supers.get(current, []))
    return False


def _class_name(iri: URIRef) -> ClassName | None:
    split = split_project_iri(str(iri))
    return ClassName(data_model=split[0], name=split[1]) if split else None


def _property_names(graph: Graph) -> frozenset[PropertyName]:
    iris = {*graph.subjects(RDF.type, OWL.ObjectProperty), *graph.subjects(RDF.type, OWL.DatatypeProperty)}
    splits = (split_project_iri(str(x)) for x in iris)
    return frozenset(PropertyName(data_model=x[0], name=x[1]) for x in splits if x)


def _own_positions(graph: Graph, cls: URIRef) -> dict[PropertyName, int]:
    """The answer also has the inherited properties, with a mark. A property without a position is the first one."""
    positions = {}
    for restriction in graph.objects(cls, RDFS.subClassOf):
        split = split_known_iri(str(graph.value(restriction, OWL.onProperty)))
        if split is None or (restriction, KNORA_API.isInherited, Literal(True)) in graph:
            continue
        position = graph.value(restriction, SALSAH_GUI.guiOrder, default=Literal(-1))
        with reading("display position"):
            positions[PropertyName(data_model=split[0], name=split[1])] = int(str(position))
    return positions
