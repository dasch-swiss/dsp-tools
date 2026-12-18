"""Typed references to controlled vocabularies and to external ontologies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.problem_types import EmptyValue
from dsp_vre._models.problem_types import InvalidFormat

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyRef:
    """
    A reference to a controlled vocabulary of the project, by its name.

    Attributes:
        name: The name of the controlled vocabulary.
    """

    name: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, str, "name"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[EmptyValue], ...]:
        """
        Check the reference.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the reference. Empty if the reference is valid.
        """
        return _formats.empty_problems(self.name, "name", parent)


@dataclass(frozen=True, kw_only=True)
class ExternalIri:
    """
    A class or a property of an external ontology, for the external mappings.

    Attributes:
        iri: The IRI of the class or property.
    """

    iri: str

    def __post_init__(self) -> None:
        errors = [
            type_error(self.iri, str, "iri"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[InvalidFormat], ...]:
        """
        Check the IRI.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the IRI. Empty if the IRI is valid.
        """
        return _formats.format_problems(self.iri, _formats.IRI, "iri", parent)
