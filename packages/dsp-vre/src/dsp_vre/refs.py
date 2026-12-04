"""Factories of the typed references."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.refs import CardinalityRef
    from dsp_vre.models.refs import ClassRef
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import DataModelRefs
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.refs import PropertyRef


def refs(data_model: str) -> DataModelRefs:
    """Bind the name of a data model for short references."""
    raise NotImplementedError


def class_ref(*, data_model: str, name: str) -> ClassRef:
    """Build a reference to a class."""
    raise NotImplementedError


def property_ref(*, data_model: str, name: str) -> PropertyRef:
    """Build a reference to a property."""
    raise NotImplementedError


def cardinality_ref(*, class_ref: ClassRef, property_ref: PropertyRef) -> CardinalityRef:
    """Build a reference to the cardinality of a property on a class."""
    raise NotImplementedError


def controlled_vocabulary_ref(*, name: str) -> ControlledVocabularyRef:
    """Build a reference to a controlled vocabulary of the project."""
    raise NotImplementedError


def external_iri(*, iri: str) -> ExternalIri:
    """Build a reference to a class or property of an external ontology."""
    raise NotImplementedError
