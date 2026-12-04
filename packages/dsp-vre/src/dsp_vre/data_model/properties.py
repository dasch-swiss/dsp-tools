"""Factories for the properties of a data model, one for each kind of value."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.data_model.models.properties import LinkProperty
from dsp_vre.models.names import PropertyName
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
    from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
    from dsp_vre.data_model.models.properties import RegionPreviewProperty
    from dsp_vre.data_model.models.properties import TextFormattedProperty
    from dsp_vre.data_model.models.properties import TextMultiLineProperty
    from dsp_vre.data_model.models.properties import TextOneLineProperty
    from dsp_vre.data_model.models.properties import TimeProperty
    from dsp_vre.data_model.models.properties import UriProperty
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.refs import ControlledVocabularyRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels


def boolean(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> BooleanProperty:
    """Build a property for a yes or no value."""
    raise NotImplementedError


def color(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> ColorProperty:
    """Build a property for a color."""
    raise NotImplementedError


def comment(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> CommentProperty:
    """Build a property for a comment."""
    raise NotImplementedError


def controlled_vocabulary(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    controlled_vocabulary: ControlledVocabularyRef,
) -> ControlledVocabularyProperty:
    """Build a property for a node of a controlled vocabulary."""
    raise NotImplementedError


def date(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DateProperty:
    """Build a property for a date."""
    raise NotImplementedError


def decimal(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> DecimalProperty:
    """Build a property for a decimal number."""
    raise NotImplementedError


def geolocation(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeolocationProperty:
    """Build a property for a geolocation."""
    raise NotImplementedError


def geoname(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> GeonameProperty:
    """Build a property for a place from GeoNames."""
    raise NotImplementedError


def integer(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> IntegerProperty:
    """Build a property for an integer."""
    raise NotImplementedError


def link(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassName | None = None,
) -> LinkProperty:
    """Build a property for a link to a resource."""
    return LinkProperty(
        name=PropertyName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        subject_class=subject_class,
        project_super_properties=to_tuple(project_super_properties, "project_super_properties"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
        target_restriction=target_restriction,
    )


def link_to_class_with_file(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
    target_restriction: ClassName | None = None,
) -> LinkToClassWithFileProperty:
    """Build a property for a link to a resource with a file."""
    raise NotImplementedError


def region_preview(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> RegionPreviewProperty:
    """Build a property for the preview of a region."""
    raise NotImplementedError


def text_formatted(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextFormattedProperty:
    """Build a property for a formatted text."""
    raise NotImplementedError


def text_multi_line(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextMultiLineProperty:
    """Build a property for a text with many lines."""
    raise NotImplementedError


def text_one_line(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TextOneLineProperty:
    """Build a property for a text in one line."""
    raise NotImplementedError


def time(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> TimeProperty:
    """Build a property for a time stamp."""
    raise NotImplementedError


def uri(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    subject_class: ClassName | None = None,
    project_super_properties: Sequence[PropertyName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> UriProperty:
    """Build a property for a URI."""
    raise NotImplementedError
