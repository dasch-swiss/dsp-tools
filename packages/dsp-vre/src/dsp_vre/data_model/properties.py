"""Factories for the properties of a data model, one for each kind of value."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.data_model.models.properties import BooleanProperty
from dsp_vre.data_model.models.properties import ColorProperty
from dsp_vre.data_model.models.properties import CommentProperty
from dsp_vre.data_model.models.properties import ControlledVocabularyProperty
from dsp_vre.data_model.models.properties import DateProperty
from dsp_vre.data_model.models.properties import DecimalProperty
from dsp_vre.data_model.models.properties import GeolocationProperty
from dsp_vre.data_model.models.properties import GeonameProperty
from dsp_vre.data_model.models.properties import IntegerProperty
from dsp_vre.data_model.models.properties import IsPartOfProperty
from dsp_vre.data_model.models.properties import LinkProperty
from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre.data_model.models.properties import RegionPreviewProperty
from dsp_vre.data_model.models.properties import SeqnumProperty
from dsp_vre.data_model.models.properties import TextFormattedProperty
from dsp_vre.data_model.models.properties import TextMultiLineProperty
from dsp_vre.data_model.models.properties import TextOneLineProperty
from dsp_vre.data_model.models.properties import TimeProperty
from dsp_vre.data_model.models.properties import UriProperty
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import PropertyName
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comment
    from dsp_vre.models.texts import Label


def boolean(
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
    """Build a property for a yes or no value."""
    return BooleanProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def color(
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
    """Build a property for a color."""
    return ColorProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def comment(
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
    """Build a property for a comment."""
    return CommentProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def controlled_vocabulary(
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
    """Build a property for a node of a controlled vocabulary."""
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


def date(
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
    """Build a property for a date."""
    return DateProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def decimal(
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
    """Build a property for a decimal number."""
    return DecimalProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def geolocation(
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
    """Build a property for a geolocation."""
    return GeolocationProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def geoname(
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
    """Build a property for a place from GeoNames."""
    return GeonameProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def integer(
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
    """Build a property for an integer."""
    return IntegerProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def link(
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
    """Build a property for a link to a resource."""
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


def link_to_class_with_file(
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
    """Build a property for a link to a resource with a file."""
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


def region_preview(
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
    """Build a property for the preview of a region."""
    return RegionPreviewProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_formatted(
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
    """Build a property for a formatted text."""
    return TextFormattedProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_multi_line(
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
    """Build a property for a text with many lines."""
    return TextMultiLineProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def text_one_line(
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
    """Build a property for a text in one line."""
    return TextOneLineProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def time(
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
    """Build a property for a time stamp."""
    return TimeProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def uri(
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
    """Build a property for a URI."""
    return UriProperty(
        name=name,
        label=label,
        comment=comment,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def is_part_of(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> IsPartOfProperty:
    """Build the link of an image to its compound object, for `classes.part_of`."""
    return IsPartOfProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def seqnum(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> SeqnumProperty:
    """Build the position of an image in its compound object, for `classes.part_of`."""
    return SeqnumProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )
