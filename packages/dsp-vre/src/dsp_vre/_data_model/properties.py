"""Factories for the properties of a data model, one for each kind of value."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._data_model.models.properties import BooleanProperty
from dsp_vre._data_model.models.properties import ColorProperty
from dsp_vre._data_model.models.properties import CommentProperty
from dsp_vre._data_model.models.properties import ControlledVocabularyProperty
from dsp_vre._data_model.models.properties import DateProperty
from dsp_vre._data_model.models.properties import DecimalProperty
from dsp_vre._data_model.models.properties import GeolocationProperty
from dsp_vre._data_model.models.properties import GeonameProperty
from dsp_vre._data_model.models.properties import IntegerProperty
from dsp_vre._data_model.models.properties import LinkProperty
from dsp_vre._data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre._data_model.models.properties import RegionPreviewProperty
from dsp_vre._data_model.models.properties import TextFormattedProperty
from dsp_vre._data_model.models.properties import TextMultiLineProperty
from dsp_vre._data_model.models.properties import TextOneLineProperty
from dsp_vre._data_model.models.properties import TimeProperty
from dsp_vre._data_model.models.properties import UriProperty
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._models.refs import ControlledVocabularyRef
    from dsp_vre._models.refs import ExternalIri
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label


def boolean_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> BooleanProperty:
    """
    Build a property for a yes or no value.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return BooleanProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def color_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> ColorProperty:
    """
    Build a property for a color.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return ColorProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def comment_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> CommentProperty:
    """
    Build a property for a comment on the resource, in a text with formatting.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return CommentProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def controlled_vocabulary_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    controlled_vocabulary: ControlledVocabularyRef,
) -> ControlledVocabularyProperty:
    """
    Build a property for a node of a controlled vocabulary.

    Args:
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

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return ControlledVocabularyProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
        controlled_vocabulary=controlled_vocabulary,
    )


def date_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DateProperty:
    """
    Build a property for a date.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return DateProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def decimal_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DecimalProperty:
    """
    Build a property for a decimal number.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return DecimalProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def geolocation_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeolocationProperty:
    """
    Build a property for a geolocation.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return GeolocationProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def geoname_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeonameProperty:
    """
    Build a property for a place from GeoNames.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return GeonameProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def integer_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> IntegerProperty:
    """
    Build a property for an integer.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return IntegerProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def link_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassName | None = None,
) -> LinkProperty:
    """
    Build a property for a link to a resource.

    Args:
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

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return LinkProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
        target_restriction=target_restriction,
    )


def link_to_class_with_file_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassName | None = None,
) -> LinkToClassWithFileProperty:
    """
    Build a property for a link to a resource with a file.

    Args:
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

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return LinkToClassWithFileProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
        target_restriction=target_restriction,
    )


def region_preview_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> RegionPreviewProperty:
    """
    Build a property for the preview of a region.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return RegionPreviewProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_formatted_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextFormattedProperty:
    """
    Build a property for a text with formatting.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return TextFormattedProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_multi_line_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextMultiLineProperty:
    """
    Build a property for a text without formatting, in a field of many lines.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return TextMultiLineProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_one_line_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextOneLineProperty:
    """
    Build a property for a text without formatting, in a field of one line.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return TextOneLineProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def time_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TimeProperty:
    """
    Build a property for a time stamp: a date and a time.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return TimeProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def uri_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> UriProperty:
    """
    Build a property for a URI.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        subject_class: Only this class and its sub-classes can have a cardinality of the property.
            `None` allows each class.
        project_super_properties: The properties of the project that the property inherits from.
            Give properties with the same type of value.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `properties`.
    """
    return UriProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )
