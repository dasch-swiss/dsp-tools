"""The visibility of a project, a class, a property or a file."""

from enum import Enum
from enum import auto


class Visibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
