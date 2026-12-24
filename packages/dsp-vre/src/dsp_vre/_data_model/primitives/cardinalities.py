"""The primitive that adds one cardinality to a class."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rdflib import URIRef

from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._data_model.primitives.data_models import read_data_models
from dsp_vre._data_model.primitives.dated_writes import write_with_version
from dsp_vre._serialisation import to_parsed
from dsp_vre._serialisation.models.project_iris import ProjectIris
from dsp_vre._serialisation.ontology import serialise_cardinality_graph_for_request

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.definitions import CardinalityDefinition
    from dsp_vre._data_model.models.on_server import DataModelVersion
    from dsp_vre._data_model.models.problems import DatedWriteProblem
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle


def add_cardinality(
    session: Session,
    shortcode: str,
    definition: CardinalityDefinition,
    *,
    position: int | None = None,
    version: DataModelVersion | None = None,
    project: ProjectHandle | None = None,
) -> Result[InDataModel[Written], AlreadyExists | DatedWriteProblem]:
    """
    Add the property to the class. Needs a project admin. The class and the property must exist.
    The cardinality exists if the class itself has the property. An inherited property does not count.

    `position` is the display position in the class. Without it, the primitive reads the class, and the property
    comes after the ones that the class has. The server shows a property without a position before all others.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer has no version of the data model.
    """
    if position is None:
        found = read_data_models(session, shortcode)
        if isinstance(found, Failure):
            return found
        position = found.value.next_position(definition.class_name)
    iris = ProjectIris(server=session.server, shortcode=shortcode)
    parsed = to_parsed.parsed_cardinality(definition, iris, position=position)
    class_iri, data_model_iri = URIRef(iris.name(definition.class_name)), URIRef(iris.data_model(definition.data_model))
    written = write_with_version(
        session,
        shortcode,
        "/v2/ontologies/cardinalities",
        definition,
        lambda date: serialise_cardinality_graph_for_request(parsed, class_iri, data_model_iri, date),
        iri=None,
        version=version,
        project=project,
    )
    if isinstance(written, Failure):
        return written
    return Success(InDataModel(done=Written(context=definition.as_context()), version=written.value))
