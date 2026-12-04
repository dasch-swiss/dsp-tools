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
    SET_VISIBILITY = auto()
    SET_FILE_VISIBILITY = auto()
    ADD_VOCABULARY = auto()
    SET_UP_PROJECT = auto()
