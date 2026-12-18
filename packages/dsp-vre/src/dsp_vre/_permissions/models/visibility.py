"""The visibility of a project, a class, a property or a file."""

from enum import Enum
from enum import auto


class Visibility(Enum):
    """
    Who can see a project, a class or a property.

    Attributes:
        PUBLIC: All users can see the data.
        PRIVATE: Only the members of the project can see the data.
    """

    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    """
    Who can see a file.

    Attributes:
        PUBLIC: All users can see the file.
        PRIVATE: Only the members of the project can see the file.
        LIMITED_VIEW: The members of the project see the file. Other users see the restricted view of the project,
            for example a smaller image.
    """

    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
