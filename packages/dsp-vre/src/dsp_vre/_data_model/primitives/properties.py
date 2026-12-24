"""The primitive that creates one property."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rdflib import Literal
from rdflib import URIRef

from dsp_vre._controlled_vocabularies.primitives import read_controlled_vocabulary
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._data_model.primitives.dated_writes import write_with_version
from dsp_vre._serialisation import to_parsed
from dsp_vre._serialisation.models.project_iris import ProjectIris
from dsp_vre._serialisation.ontology import serialise_property_graph_for_request

if TYPE_CHECKING:
    from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.definitions import PropertyDefinition
    from dsp_vre._data_model.models.on_server import DataModelVersion
    from dsp_vre._data_model.models.problems import DatedWriteProblem
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle


def create_property(
    session: Session,
    shortcode: str,
    definition: PropertyDefinition,
    *,
    version: DataModelVersion | None = None,
    project: ProjectHandle | None = None,
    vocabulary: ControlledVocabularyHandle | None = None,
) -> Result[InDataModel[Created], AlreadyExists | DatedWriteProblem]:
    """
    Create the property, without visibility. Needs a project admin.
    The data model and each item that the property refers to must exist.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer has no version of the data model.
    """
    vocabulary_iri = _vocabulary_iri(session, shortcode, definition, vocabulary)
    if isinstance(vocabulary_iri, Failure):
        return vocabulary_iri
    gui_attribute = None if vocabulary_iri.value is None else Literal(f"hlist=<{vocabulary_iri.value}>")
    parsed = to_parsed.parsed_property(definition, ProjectIris(server=session.server, shortcode=shortcode))
    written = write_with_version(
        session,
        shortcode,
        "/v2/ontologies/properties",
        definition,
        lambda date: serialise_property_graph_for_request(parsed, gui_attribute, URIRef(parsed.onto_iri), date),
        iri=parsed.name,
        version=version,
        project=project,
    )
    if isinstance(written, Failure):
        return written
    return Success(InDataModel(done=Created(context=definition.name, iri=parsed.name), version=written.value))


def _vocabulary_iri(
    session: Session, shortcode: str, definition: PropertyDefinition, vocabulary: ControlledVocabularyHandle | None
) -> Result[str | None, NotFound]:
    """
    The IRI of the handle that the caller passed. Search the vocabulary if the handle is of another vocabulary.
    As of December 2026, DSP-API also creates a property with a vocabulary that does not exist.
    """
    name = definition.controlled_vocabulary
    if name is None:
        return Success(None)
    if vocabulary and (vocabulary.server, vocabulary.shortcode, vocabulary.name) == (session.server, shortcode, name):
        return Success(vocabulary.iri)
    found = read_controlled_vocabulary(session, shortcode, name)
    return found if isinstance(found, Failure) else Success(found.value.iri)
