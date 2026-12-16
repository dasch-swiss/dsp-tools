"""Factories of the typed references."""

from __future__ import annotations

from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri


def controlled_vocabulary_ref(*, name: str) -> ControlledVocabularyRef:
    """Build a reference to a controlled vocabulary of the project."""
    return ControlledVocabularyRef(name=name)


def external_iri(*, iri: str) -> ExternalIri:
    """Build a reference to a class or property of an external ontology."""
    return ExternalIri(iri=iri)
