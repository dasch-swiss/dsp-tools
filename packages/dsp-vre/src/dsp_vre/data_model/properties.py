"""Factories for the properties of a data model, one for each kind of value."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.properties import BooleanProperty
    from dsp_vre.data_model.models.properties import ColorProperty
    from dsp_vre.data_model.models.properties import CommentProperty
    from dsp_vre.data_model.models.properties import ControlledVocabularyProperty
    from dsp_vre.data_model.models.properties import DateProperty
    from dsp_vre.data_model.models.properties import DecimalProperty
    from dsp_vre.data_model.models.properties import GeolocationProperty
    from dsp_vre.data_model.models.properties import GeonameProperty
    from dsp_vre.data_model.models.properties import IntegerProperty
    from dsp_vre.data_model.models.properties import LinkProperty
    from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
    from dsp_vre.data_model.models.properties import RegionPreviewProperty
    from dsp_vre.data_model.models.properties import TextFormattedProperty
    from dsp_vre.data_model.models.properties import TextMultiLineProperty
    from dsp_vre.data_model.models.properties import TextOneLineProperty
    from dsp_vre.data_model.models.properties import TimeProperty
    from dsp_vre.data_model.models.properties import UriProperty
    from dsp_vre.models.refs import ClassRef
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.refs import PropertyRef
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels


def boolean(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> BooleanProperty:
    """Build a property for a yes or no value."""
    raise NotImplementedError


def color(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> ColorProperty:
    """Build a property for a color."""
    raise NotImplementedError


def comment(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> CommentProperty:
    """Build a property for a comment."""
    raise NotImplementedError


def controlled_vocabulary(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    controlled_vocabulary: ControlledVocabularyRef,
) -> ControlledVocabularyProperty:
    """Build a property for a node of a controlled vocabulary."""
    raise NotImplementedError


def date(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DateProperty:
    """Build a property for a date."""
    raise NotImplementedError


def decimal(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DecimalProperty:
    """Build a property for a decimal number."""
    raise NotImplementedError


def geolocation(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeolocationProperty:
    """Build a property for a geolocation."""
    raise NotImplementedError


def geoname(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeonameProperty:
    """Build a property for a place from GeoNames."""
    raise NotImplementedError


def integer(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> IntegerProperty:
    """Build a property for an integer."""
    raise NotImplementedError


def link(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassRef | None = None,
) -> LinkProperty:
    """Build a property for a link to a resource."""
    raise NotImplementedError


def link_to_class_with_file(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassRef | None = None,
) -> LinkToClassWithFileProperty:
    """Build a property for a link to a resource with a file."""
    raise NotImplementedError


def region_preview(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> RegionPreviewProperty:
    """Build a property for the preview of a region."""
    raise NotImplementedError


def text_formatted(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextFormattedProperty:
    """Build a property for a formatted text."""
    raise NotImplementedError


def text_multi_line(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextMultiLineProperty:
    """Build a property for a text with many lines."""
    raise NotImplementedError


def text_one_line(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextOneLineProperty:
    """Build a property for a text in one line."""
    raise NotImplementedError


def time(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TimeProperty:
    """Build a property for a time stamp."""
    raise NotImplementedError


def uri(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassRef | None = None,
    project_super_properties: Sequence[PropertyRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> UriProperty:
    """Build a property for a URI."""
    raise NotImplementedError
