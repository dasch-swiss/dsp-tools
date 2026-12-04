"""Factories for the classes of a data model, one for each kind of file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.cardinality import Cardinality
    from dsp_vre.data_model.models.classes import AudioClass
    from dsp_vre.data_model.models.classes import CompressedArchiveClass
    from dsp_vre.data_model.models.classes import DocumentClass
    from dsp_vre.data_model.models.classes import ImageClass
    from dsp_vre.data_model.models.classes import PlainClass
    from dsp_vre.data_model.models.classes import TextClass
    from dsp_vre.data_model.models.classes import VideoClass
    from dsp_vre.models.refs import ClassRef
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels
    from dsp_vre.permissions.models.visibility import FileVisibility


def audio(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> AudioClass:
    """Build a class with the super-class `AudioRepresentation`."""
    raise NotImplementedError


def compressed_archive(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> CompressedArchiveClass:
    """Build a class with the super-class `ArchiveRepresentation`."""
    raise NotImplementedError


def document(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> DocumentClass:
    """Build a class with the super-class `DocumentRepresentation`."""
    raise NotImplementedError


def image(  # noqa: PLR0913  # one parameter for each field of the dataclass
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
    part_of: ClassRef | None = None,
) -> ImageClass:
    """Build a class with the super-class `StillImageRepresentation`."""
    raise NotImplementedError


def plain(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> PlainClass:
    """Build a class with the super-class `Resource`."""
    raise NotImplementedError


def text(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> TextClass:
    """Build a class with the super-class `TextRepresentation`."""
    raise NotImplementedError


def video(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    project_super_classes: Sequence[ClassRef] = (),
    external_mappings: Sequence[ExternalIri] = (),
    cardinalities: Sequence[Cardinality] = (),
    visibility: Visibility = Visibility.PUBLIC,
    file_visibility: FileVisibility | None = None,
) -> VideoClass:
    """Build a class with the super-class `MovingImageRepresentation`."""
    raise NotImplementedError
