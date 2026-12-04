from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.models.contexts import DataModelContext
    from dsp_vre.models.contexts import PropertyContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.refs import ClassRef
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.refs import PropertyRef
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels


@dataclass(frozen=True, kw_only=True)
class BooleanProperty:
    """A property for a yes or no value."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ColorProperty:
    """A property for a color."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CommentProperty:
    """A property for a comment."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyProperty:
    """A property for a node of a controlled vocabulary."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    controlled_vocabulary: ControlledVocabularyRef

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DateProperty:
    """A property for a date."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DecimalProperty:
    """A property for a decimal number."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class GeolocationProperty:
    """A property for a geolocation."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class GeonameProperty:
    """A property for a place from GeoNames."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class IntegerProperty:
    """A property for an integer."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class LinkProperty:
    """A property for a link to a resource. `target_restriction=None` allows any resource."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassRef | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class LinkToClassWithFileProperty:
    """A property for a link to a resource with a file. `target_restriction=None` allows any resource with a file."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassRef | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class RegionPreviewProperty:
    """A property for the preview of a region."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextFormattedProperty:
    """A property for a formatted text."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextMultiLineProperty:
    """A property for a text with many lines."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextOneLineProperty:
    """A property for a text in one line."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TimeProperty:
    """A property for a time stamp."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class UriProperty:
    """A property for a URI."""

    name: str
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassRef | None = None
    project_super_properties: tuple[PropertyRef, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: DataModelContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


type Property = (
    BooleanProperty
    | ColorProperty
    | CommentProperty
    | ControlledVocabularyProperty
    | DateProperty
    | DecimalProperty
    | GeolocationProperty
    | GeonameProperty
    | IntegerProperty
    | LinkProperty
    | LinkToClassWithFileProperty
    | RegionPreviewProperty
    | TextFormattedProperty
    | TextMultiLineProperty
    | TextOneLineProperty
    | TimeProperty
    | UriProperty
)
