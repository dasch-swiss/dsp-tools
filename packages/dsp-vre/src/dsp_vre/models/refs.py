"""Typed references to items by their local names."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class ClassRef:
    data_model: str
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class PropertyRef:
    data_model: str
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CardinalityRef:
    """The cardinality of one property on one class, for example to set its visibility."""

    class_ref: ClassRef
    property_ref: PropertyRef

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyRef:
    name: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ExternalIri:
    iri: str

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails, ...]:
        """`parent` is the context of the owner. The problems get it unchanged."""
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
