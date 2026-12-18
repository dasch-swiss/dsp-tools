"""The operations that a user can do in a project."""

from enum import Enum
from enum import auto


class Operation(Enum):
    """
    The operations that need a right. [`allowed_operations()`][dsp_vre._permissions.operations.allowed_operations]
    returns the ones that the user can do.

    Attributes:
        CREATE_PROJECT: The right to run [`create_project`][dsp_vre._project.operations.create_project].
        SET_LEGAL_SETTINGS: The right to run [`set_legal_settings`][dsp_vre._project.operations.set_legal_settings].
        SET_PERMISSION_SETTINGS: The right to run
            [`set_permission_settings`][dsp_vre._permissions.operations.set_permission_settings].
        ADD_USER: The right to run [`add_user`][dsp_vre._permissions.operations.add_user].
        ADD_GROUP: The right to run [`add_group`][dsp_vre._permissions.operations.add_group].
        ADD_MEMBERSHIP: The right to run [`add_membership`][dsp_vre._permissions.operations.add_membership].
        ADD_DATA_MODEL: The right to run [`add_data_model`][dsp_vre._data_model.operations.add_data_model].
        ADD_CONTROLLED_VOCABULARY: The right to run
            [`add_controlled_vocabulary`][dsp_vre._controlled_vocabularies.operations.add_controlled_vocabulary].
    """

    CREATE_PROJECT = auto()
    SET_LEGAL_SETTINGS = auto()
    SET_PERMISSION_SETTINGS = auto()
    ADD_USER = auto()
    ADD_GROUP = auto()
    ADD_MEMBERSHIP = auto()
    ADD_DATA_MODEL = auto()
    ADD_CONTROLLED_VOCABULARY = auto()
