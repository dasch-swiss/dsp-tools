"""The classes of a data model, one for each kind of file."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from dsp_vre._data_model.models.cardinality import Cardinality
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import ClassName
from dsp_vre._models.problem_types import DataModelInputProblem
from dsp_vre._models.problem_types import DuplicateCardinality
from dsp_vre._models.problem_types import FileVisibilityOnPrivateClass
from dsp_vre._models.problem_types import LimitedViewNotAllowed
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.refs import ExternalIri
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import validate_label_and_comment
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility


@dataclass(frozen=True, kw_only=True)
class AudioClass:
    """A class of the data model. On the server, a sub-class of `AudioRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class CompressedArchiveClass:
    """A class of the data model. On the server, a sub-class of `ArchiveRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class DocumentClass:
    """A class of the data model. On the server, a sub-class of `DocumentRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class PartOf:
    """
    The image is a part of a compound object, for example a page of a book. `target` is the compound object.

    Without `is_part_of` and `seqnum`, the class uses `knora-api:isPartOf` and `knora-api:seqnum`.
    A custom property is a sub-property of them, with its own name, texts and mappings.
    The class gets the cardinality `ONE` for both properties.
    """

    target: ClassName
    is_part_of: IsPartOfProperty | None = None
    seqnum: SeqnumProperty | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.target, ClassName, "target"),
            type_error(self.is_part_of, IsPartOfProperty | None, "is_part_of"),
            type_error(self.seqnum, SeqnumProperty | None, "seqnum"),
        ]
        raise_type_errors(self, errors)

    def custom_properties(self) -> tuple[IsPartOfProperty | SeqnumProperty, ...]:
        """The custom properties, without the ones of `knora-api`."""
        return tuple(prop for prop in (self.is_part_of, self.seqnum) if prop is not None)

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        """The problems of the custom properties, each with its own name as context."""
        return tuple(problem for prop in self.custom_properties() for problem in prop.validate())


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    """A class of the data model. On the server, a sub-class of `StillImageRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None
    part_of: PartOf | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
            type_error(self.part_of, PartOf | None, "part_of"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        part_of_problems = () if self.part_of is None else self.part_of.validate()
        file_problems = _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )
        return _validate_shared(self) + file_problems + part_of_problems


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    """A class of the data model. On the server, a sub-class of `Resource`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TextClass:
    """A class of the data model. On the server, a sub-class of `TextRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class VideoClass:
    """A class of the data model. On the server, a sub-class of `MovingImageRepresentation`."""

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )


type ResourceClass = (
    AudioClass | CompressedArchiveClass | DocumentClass | ImageClass | PlainClass | TextClass | VideoClass
)


def _shared_type_errors(cls: ResourceClass) -> list[str | None]:
    """The type errors of the fields that all classes have."""
    return [
        type_error(cls.name, ClassName, "name"),
        type_error(cls.label, Label, "label"),
        type_error(cls.comment, Comment | None, "comment"),
        tuple_type_error(cls.project_super_classes, ClassName, "project_super_classes"),
        tuple_type_error(cls.external_mappings, ExternalIri, "external_mappings"),
        tuple_type_error(cls.cardinalities, Cardinality, "cardinalities"),
        type_error(cls.visibility, Visibility, "visibility"),
    ]


def _validate_shared(cls: ResourceClass) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
    """
    The problems of the own name, the texts, the external mappings and the cardinalities, with the name as context.
    """
    context = cls.as_context()
    mapping_problems = tuple(problem for iri in cls.external_mappings for problem in iri.validate(context))
    return (
        cls.name.validate(context)
        + validate_label_and_comment(cls.label, cls.comment, context)
        + mapping_problems
        + _duplicate_cardinalities(cls.cardinalities, context)
    )


def _duplicate_cardinalities(
    cardinalities: tuple[Cardinality, ...], context: ClassName
) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
    """One problem for each property with more than one cardinality."""
    counts = Counter(cardinality.property_name for cardinality in cardinalities)
    return tuple(
        ProblemDetails(detail=DuplicateCardinality(property_name=name), context=context)
        for name, count in counts.items()
        if count > 1
    )


def _validate_file_visibility(
    visibility: Visibility,
    file_visibility: FileVisibility | None,
    *,
    limited_view_allowed: bool,
    context: ClassName,
) -> tuple[ProblemDetails[DataModelInputProblem], ...]:
    problems: list[ProblemDetails[DataModelInputProblem]] = []
    if file_visibility is FileVisibility.LIMITED_VIEW and not limited_view_allowed:
        problems.append(ProblemDetails(detail=LimitedViewNotAllowed(), context=context))
    if visibility is Visibility.PRIVATE and file_visibility is not None:
        problems.append(
            ProblemDetails(detail=FileVisibilityOnPrivateClass(file_visibility=file_visibility), context=context)
        )
    return tuple(problems)
