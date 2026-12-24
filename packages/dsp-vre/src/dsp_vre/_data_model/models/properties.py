"""The properties of a data model, one for each type of value."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._models.refs import ControlledVocabularyRef
from dsp_vre._models.refs import ExternalIri
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import validate_label_and_comment
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class BooleanProperty:
    """
    A property for a yes or no value.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class ColorProperty:
    """
    A property for a color.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class CommentProperty:
    """
    A property for a comment on the resource, in a text with formatting.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyProperty:
    """
    A property for a node of a controlled vocabulary.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
        controlled_vocabulary: The controlled vocabulary that the values come from.
            Build the reference with [`controlled_vocabulary_ref`][dsp_vre.vre_data_model.controlled_vocabulary_ref].
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    controlled_vocabulary: ControlledVocabularyRef

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.controlled_vocabulary, ControlledVocabularyRef, "controlled_vocabulary"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class DateProperty:
    """
    A property for a date.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class DecimalProperty:
    """
    A property for a decimal number.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class GeolocationProperty:
    """
    A property for a geolocation.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class GeonameProperty:
    """
    A property for a place from GeoNames.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class IntegerProperty:
    """
    A property for an integer.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class LinkProperty:
    """
    A property for a link to a resource.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
        target_restriction: The class of the resources that the link can target. `None` allows any resource.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassName | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.target_restriction, ClassName | None, "target_restriction"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class LinkToClassWithFileProperty:
    """
    A property for a link to a resource with a file.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
        target_restriction: The class of the resources that the link can target.
            `None` allows any resource with a file. A plain class gives a
            [`LinkTargetWithoutFile`][dsp_vre.vre_results.LinkTargetWithoutFile] problem.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    target_restriction: ClassName | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.target_restriction, ClassName | None, "target_restriction"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class RegionPreviewProperty:
    """
    A property for the preview of a region.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TextFormattedProperty:
    """
    A property for a text with formatting.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TextMultiLineProperty:
    """
    A property for a text without formatting, in a field of many lines.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TextOneLineProperty:
    """
    A property for a text without formatting, in a field of one line.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TimeProperty:
    """
    A property for a time stamp: a date and a time.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class UriProperty:
    """
    A property for a URI.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class IsPartOfProperty:
    """
    The link of an image to its compound object, for [`PartOf`][dsp_vre.vre_data_model.PartOf]. On the
    server, a sub-property of `isPartOf`.

    It has no subject class and no project super properties.
    The image class with the `part_of` gets the cardinality `ONE` of the property.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _part_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class SeqnumProperty:
    """
    The position of an image in its compound object, for [`PartOf`][dsp_vre.vre_data_model.PartOf]. On the
    server, a sub-property of `seqnum`.

    It has no subject class and no project super properties.
    The image class with the `part_of` gets the cardinality `ONE` of the property.

    Attributes:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.
    """

    name: PropertyName
    label: Label
    comment: Comment | None = None
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _part_type_errors(self))

    def as_context(self) -> PropertyName:
        """
        The name is the context of this object.

        Returns:
            The context of the property in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the property.

        Returns:
            The problems of the property. Empty if the property is valid.
        """
        return _validate_shared(self)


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
"""
All kinds of properties, for `properties` of
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model].
[`IsPartOfProperty`][dsp_vre.vre_data_model.IsPartOfProperty] and
[`SeqnumProperty`][dsp_vre.vre_data_model.SeqnumProperty] are not part of it: give them to
[`part_of(target=...)`][dsp_vre.vre_data_model.part_of].
"""


def _shared_type_errors(prop: Property) -> list[str | None]:
    """The type errors of the fields that all properties have."""
    return [
        type_error(prop.name, PropertyName, "name"),
        type_error(prop.label, Label, "label"),
        type_error(prop.comment, Comment | None, "comment"),
        type_error(prop.subject_class, ClassName | None, "subject_class"),
        tuple_type_error(prop.project_super_properties, PropertyName, "project_super_properties"),
        tuple_type_error(prop.external_mappings, ExternalIri, "external_mappings"),
        type_error(prop.visibility, Visibility, "visibility"),
    ]


def _part_type_errors(prop: IsPartOfProperty | SeqnumProperty) -> list[str | None]:
    """The type errors of the fields of the two properties of [`PartOf`][dsp_vre.vre_data_model.PartOf]."""
    return [
        type_error(prop.name, PropertyName, "name"),
        type_error(prop.label, Label, "label"),
        type_error(prop.comment, Comment | None, "comment"),
        tuple_type_error(prop.external_mappings, ExternalIri, "external_mappings"),
        type_error(prop.visibility, Visibility, "visibility"),
    ]


def _validate_shared(prop: Property | IsPartOfProperty | SeqnumProperty) -> tuple[ProblemDetails, ...]:
    """The problems of the own name, the texts and the external mappings, with the name as context."""
    context = prop.as_context()
    mapping_problems = tuple(problem for iri in prop.external_mappings for problem in iri.validate(context))
    return (
        prop.name.validate(context) + validate_label_and_comment(prop.label, prop.comment, context) + mapping_problems
    )
