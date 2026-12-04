"""Factories of the typed references."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import ExternalIri


def controlled_vocabulary_ref(*, name: str) -> ControlledVocabularyRef:
    """Build a reference to a controlled vocabulary of the project."""
    raise NotImplementedError


def external_iri(*, iri: str) -> ExternalIri:
    """Build a reference to a class or property of an external ontology."""
    raise NotImplementedError
