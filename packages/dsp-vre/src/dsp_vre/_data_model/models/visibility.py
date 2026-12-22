"""One visibility of a class, of a property or of the files of a class: each has its own write."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._constants import KNORA_API_NAME
from dsp_vre._data_model.models.classes import AudioClass
from dsp_vre._data_model.models.classes import CompressedArchiveClass
from dsp_vre._data_model.models.classes import DocumentClass
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.classes import TextClass
from dsp_vre._data_model.models.classes import VideoClass
from dsp_vre._models.contexts import FileVisibilityContext
from dsp_vre._models.contexts import VisibilityContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._permissions.grants import GRANTS
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.properties import IsPartOfProperty
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._data_model.models.properties import SeqnumProperty

_FILE_VALUES: dict[type[ResourceClass], str] = {
    AudioClass: "hasAudioFileValue",
    CompressedArchiveClass: "hasArchiveFileValue",
    DocumentClass: "hasDocumentFileValue",
    ImageClass: "hasStillImageFileValue",
    TextClass: "hasTextFileValue",
    VideoClass: "hasMovingImageFileValue",
}


@dataclass(frozen=True, kw_only=True)
class VisibilityTarget:
    """
    What a visibility on the server applies to: all resources of a class, all values of a property,
    or the values of the property on the resources of the class if both are given.
    """

    class_name: ClassName | None = None
    property_name: PropertyName | None = None


@dataclass(frozen=True, kw_only=True)
class VisibilityDefinition:
    """
    The visibility that the input gives to a target. `item` is the class or the property of the input.
    A target with a class and a property is the files of the class.
    """

    item: ClassName | PropertyName
    target: VisibilityTarget
    visibility: Visibility | FileVisibility

    @classmethod
    def from_class(cls, resource_class: ResourceClass) -> VisibilityDefinition:
        name = resource_class.name
        return cls(
            item=name,
            target=VisibilityTarget(class_name=name),
            visibility=resource_class.visibility,
        )

    @classmethod
    def from_files(cls, resource_class: ResourceClass) -> VisibilityDefinition | None:
        """
        The visibility of the files of the class. `None` for a class without files.
        On the server, the visibility of a class does not apply to its files. Thus the files of a private class
        need their own private visibility.
        """
        if isinstance(resource_class, PlainClass):
            return None
        name = resource_class.name
        is_private = resource_class.visibility is Visibility.PRIVATE
        return cls(
            item=name,
            target=VisibilityTarget(
                class_name=name,
                property_name=PropertyName(data_model=KNORA_API_NAME, name=_FILE_VALUES[type(resource_class)]),
            ),
            visibility=FileVisibility.PRIVATE
            if is_private
            else resource_class.file_visibility or FileVisibility.PUBLIC,
        )

    @classmethod
    def from_property(cls, prop: Property | IsPartOfProperty | SeqnumProperty) -> VisibilityDefinition:
        return cls(
            item=prop.name,
            target=VisibilityTarget(property_name=prop.name),
            visibility=prop.visibility,
        )

    def as_context(self) -> VisibilityContext | FileVisibilityContext:
        if self.target.class_name and self.target.property_name:
            return FileVisibilityContext(class_name=self.target.class_name)
        return VisibilityContext(item=self.item)

    @property
    def is_public(self) -> bool:
        """A public item needs no visibility of its own, because it has the visibility of the project."""
        return self.visibility in (Visibility.PUBLIC, FileVisibility.PUBLIC)

    def has_grants(self, on_server: frozenset[tuple[str, str]]) -> bool:
        """If the visibility on the server is the one of the input."""
        return frozenset(GRANTS[self.visibility]) == on_server
