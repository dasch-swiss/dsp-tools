from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto


class ProjectDefaultPermissions(Enum):
    PUBLIC = auto()
    PRIVATE = auto()


@dataclass(kw_only=True)
class FilePermissions:
    all_limited_view: bool = False
    still_image_slection: set[str] | None = None
    movie_selection: set[str] | None = None
    audio_selection: set[str] | None = None

    def set_all_assets_to_limited_access(self) -> FilePermissions:
        self.all_limited_view = True
        return self

    def set_restriction_selection(
        self, *, images: set[str] | None = None, movie: set[str] | None = None, audio: set[str] | None = None
    ) -> FilePermissions:
        self.still_image_slection = images
        self.movie_selection = movie
        self.audio_selection = audio
        return self
