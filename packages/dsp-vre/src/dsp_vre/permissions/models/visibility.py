"""The visibility of a project, a class, a property or a file."""

from enum import Enum
from enum import auto


class Visibility(Enum):
    """Who can see a project, a class or a property."""

    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    """Who can see a file. LIMITED_VIEW shows a file with a restriction, for example a smaller image."""

    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
