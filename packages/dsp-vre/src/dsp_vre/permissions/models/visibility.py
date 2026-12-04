from enum import Enum
from enum import auto


class Visibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
