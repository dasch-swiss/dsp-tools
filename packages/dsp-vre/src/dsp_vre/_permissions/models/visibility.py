"""The visibility of a project, a class, a property or a file."""

from enum import Enum
from enum import auto


class Visibility(Enum):
    """
    Who can see a project, a class or a property.

    Attributes:
        PUBLIC: For a project, each person can see the data, also without a login.
            A public class or property has the visibility of its project.
        PRIVATE: Only the members of the project can see the data.
    """

    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    """
    Who can see a file.

    Attributes:
        PUBLIC: The file has the visibility of its class.
        PRIVATE: Only the members of the project can see the file. Not supported yet: a class with a private
            file is a problem.
        LIMITED_VIEW: The members of the project see the file. Other users see the restricted view of the project,
            for example a smaller image.
    """

    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
