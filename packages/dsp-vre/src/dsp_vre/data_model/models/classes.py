from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.data_model.models.cardinality import Cardinality
    from dsp_vre.models.contexts import ClassContext
    from dsp_vre.models.contexts import DataModelContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.refs import ClassRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels
    from dsp_vre.permissions.models.visibility import FileVisibility


@dataclass(frozen=True, kw_only=True)
class AudioClass:
    """A class of the data model. On the server, a sub-class of `AudioRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CompressedArchiveClass:
    """A class of the data model. On the server, a sub-class of `ArchiveRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DocumentClass:
    """A class of the data model. On the server, a sub-class of `DocumentRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    """A class of the data model. On the server, a sub-class of `StillImageRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None
    part_of: ClassRef | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    """A class of the data model. On the server, a sub-class of `Resource`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextClass:
    """A class of the data model. On the server, a sub-class of `TextRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class VideoClass:
    """A class of the data model. On the server, a sub-class of `MovingImageRepresentation`."""

    name: str
    labels: Labels
    comments: Comments | None = None
    project_super_classes: tuple[ClassRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ClassContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


type ResourceClass = (
    AudioClass | CompressedArchiveClass | DocumentClass | ImageClass | PlainClass | TextClass | VideoClass
)
