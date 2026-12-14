"""The operations that a user can do in a project."""

from enum import Enum
from enum import auto


class Operation(Enum):
    """The operations that need a right. `allowed_operations()` returns the ones that the user can do."""

    CREATE_PROJECT = auto()
    SET_LEGAL_SETTINGS = auto()
    SET_PERMISSION_SETTINGS = auto()
    ADD_USER = auto()
    ADD_GROUP = auto()
    ADD_MEMBERSHIP = auto()
    ADD_DATA_MODEL = auto()
    ADD_CONTROLLED_VOCABULARY = auto()
