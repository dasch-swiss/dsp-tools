"""Factories for the classes of a data model, one for each kind of file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.data_model.models.classes import AudioClass
from dsp_vre.data_model.models.classes import CompressedArchiveClass
from dsp_vre.data_model.models.classes import DocumentClass
from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.classes import PartOf
from dsp_vre.data_model.models.classes import PlainClass
from dsp_vre.data_model.models.classes import TextClass
from dsp_vre.data_model.models.classes import VideoClass
from dsp_vre.models.names import ClassName
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.cardinality import Cardinality
    from dsp_vre.data_model.models.properties import IsPartOfProperty
    from dsp_vre.data_model.models.properties import SeqnumProperty
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels
    from dsp_vre.permissions.models.visibility import FileVisibility


def audio(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> AudioClass:
    """Build a class with the super-class `AudioRepresentation`."""
    return AudioClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def compressed_archive(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> CompressedArchiveClass:
    """Build a class with the super-class `ArchiveRepresentation`."""
    return CompressedArchiveClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def document(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> DocumentClass:
    """Build a class with the super-class `DocumentRepresentation`."""
    return DocumentClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def image(  # noqa: PLR0913  # one parameter for each field of the dataclass
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
    part_of: PartOf | None = None,
) -> ImageClass:
    """Build a class with the super-class `StillImageRepresentation`."""
    return ImageClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
        part_of=part_of,
    )


def plain(
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> PlainClass:
    """Build a class with the super-class `Resource`."""
    return PlainClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
    )


def text(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> TextClass:
    """Build a class with the super-class `TextRepresentation`."""
    return TextClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def video(  # noqa: PLR0913  # `data_model` and `name`, then one parameter for each other field
    *,
    data_model: str,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassName] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> VideoClass:
    """Build a class with the super-class `MovingImageRepresentation`."""
    return VideoClass(
        name=ClassName(data_model=data_model, name=name),
        labels=labels,
        comments=comments,
        project_super_classes=to_tuple(project_super_classes, "project_super_classes"),
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        cardinalities=to_tuple(cardinalities, "cardinalities"),
        visibility=visibility,
        file_visibility=file_visibility,
    )


def part_of(
    *,
    target: ClassName,
    is_part_of: IsPartOfProperty | None = None,
    seqnum: SeqnumProperty | None = None,
) -> PartOf:
    """Build the `part_of` of an image class. Without custom properties, it uses the ones of `knora-api`."""
    return PartOf(target=target, is_part_of=is_part_of, seqnum=seqnum)
