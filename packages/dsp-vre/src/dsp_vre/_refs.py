"""Factories of the typed references."""

from __future__ import annotations

from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri


def controlled_vocabulary_ref(*, name: str) -> ControlledVocabularyRef:
    """
    Build a reference to a controlled vocabulary of the project.

    Add the controlled vocabulary with
    [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies]
    before [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model].
    Else [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] gives an
    [`UnresolvedReference`][dsp_vre.vre_results.UnresolvedReference] problem.

    Args:
        name: The name of the controlled vocabulary.

    Returns:
        The reference.
    """
    return ControlledVocabularyRef(name=name)


def external_iri(*, iri: str) -> ExternalIri:
    """
    Build a reference to a class or property of an external ontology.

    dsp-vre checks only the format of the IRI, not that the IRI exists.

    Args:
        iri: The IRI of the class or property. It starts with `http://` or `https://`.

    Returns:
        The reference.
    """
    return ExternalIri(iri=iri)
