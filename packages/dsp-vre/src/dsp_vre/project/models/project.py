from __future__ import annotations

from dataclasses import dataclass

from dsp_vre.models import _formats
from dsp_vre.models._type_check import raise_type_errors
from dsp_vre.models._type_check import tuple_type_error
from dsp_vre.models._type_check import type_error
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import InvalidShortcode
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
        errors = [
            type_error(self.shortcode, str, "shortcode"),
            type_error(self.shortname, str, "shortname"),
            type_error(self.longname, str, "longname"),
            type_error(self.descriptions, Descriptions | None, "descriptions"),
            tuple_type_error(self.keywords, str, "keywords"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ProjectContext:
        """The context of this object."""
        return ProjectContext(shortcode=self.shortcode)

    def validate(self) -> tuple[ProblemDetails, ...]:
        context = self.as_context()
        description_problems = () if self.descriptions is None else self.descriptions.validate(context)
        return (
            _shortcode_problems(self.shortcode, context)
            + _formats.format_problems(self.shortname, _formats.NCNAME, "shortname", context)
            + _formats.empty_problems(self.longname, "longname", context)
            + _formats.empty_item_problems(self.keywords, "keywords", context)
            + description_problems
        )


def _shortcode_problems(shortcode: str, context: ProjectContext) -> tuple[ProblemDetails, ...]:
    if _formats.SHORTCODE.fullmatch(shortcode):
        return ()
    return (ProblemDetails(detail=InvalidShortcode(shortcode=shortcode), context=context),)
