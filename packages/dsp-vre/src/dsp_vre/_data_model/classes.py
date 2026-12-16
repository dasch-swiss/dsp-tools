"""Factories for the classes of a data model, one for each kind of file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._data_model.models.classes import AudioClass
from dsp_vre._data_model.models.classes import CompressedArchiveClass
from dsp_vre._data_model.models.classes import DocumentClass
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PartOf
from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.classes import TextClass
from dsp_vre._data_model.models.classes import VideoClass
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._data_model.models.cardinality import Cardinality
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.refs import ExternalIri
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label
    from dsp_vre._permissions.models.visibility import FileVisibility


def audio_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> AudioClass:
    """Build a class with the super-class `AudioRepresentation`."""
    return AudioClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def compressed_archive_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> CompressedArchiveClass:
    """Build a class with the super-class `ArchiveRepresentation`."""
    return CompressedArchiveClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def document_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> DocumentClass:
    """Build a class with the super-class `DocumentRepresentation`."""
    return DocumentClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def image_class(  # noqa: PLR0913  # one parameter for each field of the dataclass
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
    part_of: PartOf | None = None,
) -> ImageClass:
    """Build a class with the super-class `StillImageRepresentation`."""
    return ImageClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
        part_of=part_of,
    )


def plain_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> PlainClass:
    """Build a class with the super-class `Resource`."""
    return PlainClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
    )


def text_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> TextClass:
    """Build a class with the super-class `TextRepresentation`."""
    return TextClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def video_class(
    name: ClassName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> VideoClass:
    """Build a class with the super-class `MovingImageRepresentation`."""
    return VideoClass(
        name=name,
        label=label,
        comment=comment,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )
