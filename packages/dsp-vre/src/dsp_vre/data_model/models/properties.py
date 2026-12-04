from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre.models._type_check import raise_type_errors
from dsp_vre.models._type_check import tuple_type_error
from dsp_vre.models._type_check import type_error
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.refs import ExternalIri
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import validate_labels_and_comments
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.refs import ControlledVocabularyRef


@dataclass(frozen=True, kw_only=True)
class BooleanProperty:
    """A property for a yes or no value."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ColorProperty:
    """A property for a color."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class CommentProperty:
    """A property for a comment."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyProperty:
    """A property for a node of a controlled vocabulary."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    controlled_vocabulary: ControlledVocabularyRef

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DateProperty:
    """A property for a date."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class DecimalProperty:
    """A property for a decimal number."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class GeolocationProperty:
    """A property for a geolocation."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class GeonameProperty:
    """A property for a place from GeoNames."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class IntegerProperty:
    """A property for an integer."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class LinkProperty:
    """A property for a link to a resource. `target_restriction=None` allows any resource."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassName | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, PropertyName, "name"),
            type_error(self.labels, Labels, "labels"),
            type_error(self.comments, Comments | None, "comments"),
            type_error(self.subject_class, ClassName | None, "subject_class"),
            tuple_type_error(self.project_super_properties, PropertyName, "project_super_properties"),
            tuple_type_error(self.external_mappings, ExternalIri, "external_mappings"),
            type_error(self.visibility, Visibility, "visibility"),
            type_error(self.target_restriction, ClassName | None, "target_restriction"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        return validate_labels_and_comments(self.labels, self.comments, self.as_context())


@dataclass(frozen=True, kw_only=True)
class LinkToClassWithFileProperty:
    """A property for a link to a resource with a file. `target_restriction=None` allows any resource with a file."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassName | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class RegionPreviewProperty:
    """A property for the preview of a region."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextFormattedProperty:
    """A property for a formatted text."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextMultiLineProperty:
    """A property for a text with many lines."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TextOneLineProperty:
    """A property for a text in one line."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class TimeProperty:
    """A property for a time stamp."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class UriProperty:
    """A property for a URI."""

    name: PropertyName
    labels: Labels
    comments: Comments | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> PropertyName:
        """The name is the context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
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
