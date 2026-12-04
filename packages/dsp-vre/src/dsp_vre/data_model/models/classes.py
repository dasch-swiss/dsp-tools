from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.data_model.models.cardinality import Cardinality
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels
    from dsp_vre.permissions.models.visibility import FileVisibility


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
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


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
