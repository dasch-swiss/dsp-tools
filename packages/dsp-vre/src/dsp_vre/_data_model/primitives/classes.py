"""The primitive that creates one class."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rdflib import URIRef

from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._data_model.primitives.dated_writes import write_with_version
from dsp_vre._serialisation import to_parsed
from dsp_vre._serialisation.models.project_iris import ProjectIris
from dsp_vre._serialisation.ontology import serialise_class_graph_for_request

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.definitions import ClassDefinition
    from dsp_vre._data_model.models.on_server import DataModelVersion
    from dsp_vre._data_model.models.problems import DatedWriteProblem
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle


def create_class(
    session: Session,
    shortcode: str,
    definition: ClassDefinition,
    *,
    version: DataModelVersion | None = None,
    project: ProjectHandle | None = None,
) -> Result[InDataModel[Created], AlreadyExists | DatedWriteProblem]:
    """
    Create the class, without cardinalities and visibility. Needs a project admin.
    The data model and the super-classes must exist.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer has no version of the data model.
    """
    parsed = to_parsed.parsed_class(definition, ProjectIris(server=session.server, shortcode=shortcode))
    written = write_with_version(
        session,
        shortcode,
        "/v2/ontologies/classes",
        definition,
        lambda date: serialise_class_graph_for_request(parsed, URIRef(parsed.onto_iri), date),
        iri=parsed.name,
        version=version,
        project=project,
    )
    if isinstance(written, Failure):
        return written
    return Success(InDataModel(done=Created(context=definition.name, iri=parsed.name), version=written.value))
