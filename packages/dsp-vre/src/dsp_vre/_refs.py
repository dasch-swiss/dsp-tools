"""Factories of the typed references."""

from __future__ import annotations

from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri


def controlled_vocabulary_ref(*, name: str) -> ControlledVocabularyRef:
    """
    Build a reference to a controlled vocabulary of the project.

    Args:
        name: The name of the controlled vocabulary.

    Returns:
        The reference.
    """
    return ControlledVocabularyRef(name=name)


def external_iri(*, iri: str) -> ExternalIri:
    """
    Build a reference to a class or property of an external ontology.

    Args:
        iri: The IRI of the class or property.

    Returns:
        The reference.
    """
    return ExternalIri(iri=iri)
