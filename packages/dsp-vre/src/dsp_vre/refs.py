"""Typed references to items by their local names, and their factories."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.problems import Problem

# TODO: this is not cleanly separated, the classes and functions are mixed, this is not done this way in others. This should be a convention.


@dataclass(frozen=True, kw_only=True)
class ClassRef:
    data_model: str
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class PropertyRef:
    data_model: str
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CardinalityRef:
    """The cardinality of one property on one class, for example to set its visibility."""

    class_ref: ClassRef
    property_ref: PropertyRef

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyRef:
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ExternalIri:
    iri: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self) -> tuple[Problem, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DataModelRefs:
    """References with a bound data model name, for example `refs("biblio").cls("Book")`."""

    data_model: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def cls(self, name: str) -> ClassRef:
        raise NotImplementedError

    def prop(self, name: str) -> PropertyRef:
        raise NotImplementedError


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
