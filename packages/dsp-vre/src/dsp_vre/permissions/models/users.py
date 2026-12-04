from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre.models.texts import Language

if TYPE_CHECKING:
    from dsp_vre.models.contexts import GroupContext
    from dsp_vre.models.contexts import ProjectContext
    from dsp_vre.models.contexts import UserContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.texts import Descriptions


@dataclass(frozen=True, kw_only=True)
class User:
    """A person who can log in. A user exists without a project."""

    username: str
    email: str
    given_name: str
    family_name: str
    password: str
    language: Language = Language.EN

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> UserContext:
        """The context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class Group:
    """A custom group of the project. It has members only."""

    name: str
    descriptions: Descriptions | None = None

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> GroupContext:
        """The context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


class ProjectRole(Enum):
    READ = auto()
    WRITE = auto()
    ADMIN = auto()


@dataclass(frozen=True, kw_only=True)
class ProjectMembership:
    """Connects a user to the project, with one project role and custom groups."""

    username: str
    role: ProjectRole
    groups: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails, ...]:
        """The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`."""
        raise NotImplementedError
