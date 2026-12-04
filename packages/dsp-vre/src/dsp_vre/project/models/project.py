from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import ProjectContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.texts import Descriptions


@dataclass(frozen=True, kw_only=True)
class Project:
    """The identity and description of a project. A system admin creates it."""

    shortcode: str
    shortname: str
    longname: str
    descriptions: Descriptions | None = None
    keywords: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ProjectContext:
        """The context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError
