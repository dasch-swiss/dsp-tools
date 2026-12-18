"""User accounts, custom groups, project roles and memberships."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import UserContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problem_types import GroupProblem
from dsp_vre._models.problem_types import MembershipProblem
from dsp_vre._models.problem_types import UserProblem
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Language

if TYPE_CHECKING:
    from dsp_vre._models.contexts import ProjectContext


@dataclass(frozen=True, kw_only=True)
class User:
    """
    A person who can log in. A user exists without a project.

    Attributes:
        username: The username of the user.
        email: The email of the user.
        given_name: The given name of the user.
        family_name: The family name of the user.
        password: The password of the user.
        language: The preferred language of the user.
    """

    username: str
    email: str
    given_name: str
    family_name: str
    password: str
    language: Language = Language.EN

    def __post_init__(self) -> None:
        errors = [
            type_error(self.username, str, "username"),
            type_error(self.email, str, "email"),
            type_error(self.given_name, str, "given_name"),
            type_error(self.family_name, str, "family_name"),
            type_error(self.password, str, "password"),
            type_error(self.language, Language, "language"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> UserContext:
        """
        The context of this object.

        Returns:
            The context of the user in a problem or a result.
        """
        return UserContext(username=self.username)

    def validate(self) -> tuple[ProblemDetails[UserProblem], ...]:
        """
        Check the user.

        Returns:
            The problems of the user. Empty if the user is valid.
        """
        context = self.as_context()
        return (
            _formats.format_problems(self.username, _formats.USERNAME, "username", context)
            + _formats.format_problems(self.email, _formats.EMAIL, "email", context)
            + _formats.empty_problems(self.given_name, "given_name", context)
            + _formats.empty_problems(self.family_name, "family_name", context)
            + _formats.empty_problems(self.password, "password", context)
        )


@dataclass(frozen=True, kw_only=True)
class UserAccount:
    """
    A user on the server, by username and email.

    Attributes:
        username: The username of the user on the server.
        email: The email of the user on the server.
    """

    username: str
    email: str

    def __post_init__(self) -> None:
        errors = [type_error(self.username, str, "username"), type_error(self.email, str, "email")]
        raise_type_errors(self, errors)


@dataclass(frozen=True, kw_only=True)
class Group:
    """
    A custom group of the project. It has members only.

    Attributes:
        name: The name of the group in its project.
        description: The description of the group.
    """

    name: str
    description: Description

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, str, "name"),
            type_error(self.description, Description, "description"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> GroupContext:
        """
        The context of this object.

        Returns:
            The context of the group in a problem or a result.
        """
        return GroupContext(group=self.name)

    def validate(self) -> tuple[ProblemDetails[GroupProblem], ...]:
        """
        Check the group.

        Returns:
            The problems of the group. Empty if the group is valid.
        """
        context = self.as_context()
        return (
            *_formats.format_problems(self.name, _formats.GROUP_NAME, "name", context),
            *self.description.validate(context),
        )


class ProjectRole(Enum):
    """
    The level of work that a member can do in a project.

    Attributes:
        READ: The member can see the private data of the project. `dsp-vre` does not support it yet.
        WRITE: The member can create, change and delete data, but cannot change its permissions.
        ADMIN: The member can also change the permissions, the data model, the users and the legal settings.
    """

    READ = auto()
    WRITE = auto()
    ADMIN = auto()


@dataclass(frozen=True, kw_only=True)
class ProjectMembership:
    """
    Connects a user to the project, with one project role and custom groups.
    The user on the server must have both the username and the email of `user`.

    Attributes:
        user: The user on the server.
        role: The project role of the user.
        groups: The names of the custom groups of the project that the user joins.
    """

    user: UserAccount
    role: ProjectRole
    groups: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        errors = [
            type_error(self.user, UserAccount, "user"),
            type_error(self.role, ProjectRole, "role"),
            tuple_type_error(self.groups, str, "groups"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails[MembershipProblem], ...]:
        """
        Check the membership.

        The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`.

        Args:
            parent: The context of the project.

        Returns:
            The problems of the membership. Empty if the membership is valid.
        """
        context = None if parent is None else MembershipContext(shortcode=parent.shortcode, username=self.user.username)
        return (
            _formats.format_problems(self.user.email, _formats.EMAIL, "email", context)
            + _formats.empty_item_problems(self.groups, "groups", context)
            + _duplicate_groups(self.groups, context)
        )


def _duplicate_groups(
    groups: tuple[str, ...], context: MembershipContext | None
) -> tuple[ProblemDetails[DuplicateName], ...]:
    """One problem for each group that occurs more than once."""
    counts = Counter(groups)
    return tuple(
        ProblemDetails(detail=DuplicateName(name=group), context=context)
        for group, count in counts.items()
        if count > 1
    )
