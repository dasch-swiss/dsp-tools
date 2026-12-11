"""
The input of the check across items, and the items on the server.

`dsp-vre` builds these dataclasses itself, thus they have no factory.
"""

from __future__ import annotations

from dataclasses import dataclass

from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.data_model.models.properties import Property
from dsp_vre.models._type_check import frozenset_type_error
from dsp_vre.models._type_check import raise_type_errors
from dsp_vre.models._type_check import tuple_type_error
from dsp_vre.models._type_check import type_error
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.users import Group
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import User


@dataclass(frozen=True, kw_only=True)
class ProjectInput:
    """The complete input of one operation. `shortcode` gives the context of the memberships."""

    shortcode: str
    permission_settings: ProjectPermissionSettings | None = None
    controlled_vocabularies: tuple[ControlledVocabulary, ...] = ()
    data_models: tuple[DataModel, ...] = ()
    classes: tuple[ResourceClass, ...] = ()
    properties: tuple[Property, ...] = ()
    groups: tuple[Group, ...] = ()
    users: tuple[User, ...] = ()
    memberships: tuple[ProjectMembership, ...] = ()

    def __post_init__(self) -> None:
        errors = [
            type_error(self.shortcode, str, "shortcode"),
            type_error(self.permission_settings, ProjectPermissionSettings | None, "permission_settings"),
            tuple_type_error(self.controlled_vocabularies, ControlledVocabulary, "controlled_vocabularies"),
            tuple_type_error(self.data_models, DataModel, "data_models"),
            tuple_type_error(self.classes, ResourceClass.__value__, "classes"),
            tuple_type_error(self.properties, Property.__value__, "properties"),
            tuple_type_error(self.groups, Group, "groups"),
            tuple_type_error(self.users, User, "users"),
            tuple_type_error(self.memberships, ProjectMembership, "memberships"),
        ]
        raise_type_errors(self, errors)


@dataclass(frozen=True, kw_only=True)
class UserAccount:
    """A user on the server, by username and email."""

    username: str
    email: str

    def __post_init__(self) -> None:
        errors = [type_error(self.username, str, "username"), type_error(self.email, str, "email")]
        raise_type_errors(self, errors)


@dataclass(frozen=True, kw_only=True)
class ExistingItems:
    """The items of the project on the server. The classes are split by kind, because some rules need the kind."""

    data_models: frozenset[str] = frozenset()
    plain_classes: frozenset[ClassName] = frozenset()
    classes_with_file: frozenset[ClassName] = frozenset()
    properties: frozenset[PropertyName] = frozenset()
    controlled_vocabularies: frozenset[str] = frozenset()
    node_names: frozenset[str] = frozenset()
    groups: frozenset[str] = frozenset()
    users: frozenset[UserAccount] = frozenset()

    def __post_init__(self) -> None:
        errors = [
            frozenset_type_error(self.data_models, str, "data_models"),
            frozenset_type_error(self.plain_classes, ClassName, "plain_classes"),
            frozenset_type_error(self.classes_with_file, ClassName, "classes_with_file"),
            frozenset_type_error(self.properties, PropertyName, "properties"),
            frozenset_type_error(self.controlled_vocabularies, str, "controlled_vocabularies"),
            frozenset_type_error(self.node_names, str, "node_names"),
            frozenset_type_error(self.groups, str, "groups"),
            frozenset_type_error(self.users, UserAccount, "users"),
        ]
        raise_type_errors(self, errors)
