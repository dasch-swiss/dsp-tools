"""The operations that a user can do in a project."""

from enum import Enum
from enum import auto


class Operation(Enum):
    """
    The operations that need a right. [`allowed_operations`][dsp_vre.vre_permissions.allowed_operations]
    returns the ones that the user can do. The variants of an operation need the same right.
    An operation that only reads needs no right, thus it has no member, for example
    [`validate_data_model`][dsp_vre.vre_data_model.validate_data_model].

    Attributes:
        CREATE_PROJECT: The right to run [`create_project`][dsp_vre.vre_project.create_project]. For a project that
            exists, [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] needs no right.
        SET_LEGAL_SETTINGS: The right to run [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings].
        SET_PERMISSION_SETTINGS: The right to set all permission settings with
            [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]. The restricted view alone
            needs only a project admin.
        CREATE_USERS: The right to run [`create_users`][dsp_vre.vre_permissions.create_users].
        CREATE_GROUPS: The right to run
            [`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups].
        ADD_MEMBERSHIPS: The right to run
            [`add_or_skip_memberships`][dsp_vre.vre_permissions.add_or_skip_memberships].
        CREATE_DATA_MODEL: The right to run
            [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model].
        CREATE_CONTROLLED_VOCABULARIES: The right to run
            [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies].
    """

    CREATE_PROJECT = auto()
    SET_LEGAL_SETTINGS = auto()
    SET_PERMISSION_SETTINGS = auto()
    CREATE_USERS = auto()
    CREATE_GROUPS = auto()
    ADD_MEMBERSHIPS = auto()
    CREATE_DATA_MODEL = auto()
    CREATE_CONTROLLED_VOCABULARIES = auto()
