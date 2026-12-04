from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from dsp_vre.data_model.models.cardinality import Cardinality
from dsp_vre.models._type_check import raise_type_errors
from dsp_vre.models._type_check import tuple_type_error
from dsp_vre.models._type_check import type_error
from dsp_vre.models.names import ClassName
from dsp_vre.models.problem_types import DuplicateCardinality
from dsp_vre.models.problem_types import FileVisibilityOnPrivateClass
from dsp_vre.models.problem_types import LimitedViewNotAllowed
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ExternalIri
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import validate_labels_and_comments
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility


@dataclass(frozen=True, kw_only=True)
class AudioClass:
    """A class of the data model. On the server, a sub-class of `AudioRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CompressedArchiveClass:
    """A class of the data model. On the server, a sub-class of `ArchiveRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DocumentClass:
    """A class of the data model. On the server, a sub-class of `DocumentRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, ClassName, "name"),
            type_error(self.labels, Labels, "labels"),
            type_error(self.comments, Comments | None, "comments"),
            tuple_type_error(self.project_super_classes, ClassName, "project_super_classes"),
            tuple_type_error(self.external_mappings, ExternalIri, "external_mappings"),
            tuple_type_error(self.cardinalities, Cardinality, "cardinalities"),
            type_error(self.visibility, Visibility, "visibility"),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        context = self.as_context()
        return (
            validate_labels_and_comments(self.labels, self.comments, context)
            + _duplicate_cardinalities(self.cardinalities, context)
            + _validate_file_visibility(
                self.visibility, self.file_visibility, limited_view_allowed=False, context=context
            )
        )


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    """A class of the data model. On the server, a sub-class of `StillImageRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None
    part_of: ClassName | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    """A class of the data model. On the server, a sub-class of `Resource`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextClass:
    """A class of the data model. On the server, a sub-class of `TextRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class VideoClass:
    """A class of the data model. On the server, a sub-class of `MovingImageRepresentation`."""

    name: ClassName
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


type ResourceClass = (
    AudioClass | CompressedArchiveClass | DocumentClass | ImageClass | PlainClass | TextClass | VideoClass
)


def _duplicate_cardinalities(cardinalities: tuple[Cardinality, ...], context: ClassName) -> tuple[ProblemDetails, ...]:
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
) -> tuple[ProblemDetails, ...]:
    problems: list[ProblemDetails] = []
    if file_visibility is FileVisibility.LIMITED_VIEW and not limited_view_allowed:
        problems.append(ProblemDetails(detail=LimitedViewNotAllowed(), context=context))
    if visibility is Visibility.PRIVATE and file_visibility is not None:
        problems.append(
            ProblemDetails(detail=FileVisibilityOnPrivateClass(file_visibility=file_visibility), context=context)
        )
    return tuple(problems)
