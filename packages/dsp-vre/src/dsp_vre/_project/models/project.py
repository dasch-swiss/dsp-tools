"""Projects: each holds all other items of one research project."""

from __future__ import annotations

from dataclasses import dataclass

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.problem_types import InvalidShortcode
from dsp_vre._models.problem_types import MissingValue
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Description


@dataclass(frozen=True, kw_only=True)
class Project:
    """
    A project for [`create_project`][dsp_vre.vre_project.create_project]. Build it with
    [`vre_project.project`][dsp_vre.vre_project.project], which gives the rules of the fields.

    Attributes:
        shortcode: The shortcode of the project.
        shortname: The short name of the project.
        longname: The full name of the project.
        description: The description of the project.
        keywords: The keywords of the project.
    """

    shortcode: str
    shortname: str
    longname: str
    description: Description
    keywords: tuple[str, ...]

    def __post_init__(self) -> None:
        errors = [
            type_error(self.shortcode, str, "shortcode"),
            type_error(self.shortname, str, "shortname"),
            type_error(self.longname, str, "longname"),
            type_error(self.description, Description, "description"),
            tuple_type_error(self.keywords, str, "keywords"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ProjectContext:
        """
        The context of this object.

        Returns:
            The context of the project in a problem or a result.
        """
        return ProjectContext(shortcode=self.shortcode)

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the project. [`create_project`][dsp_vre.vre_project.create_project] runs the same check before it calls
        the server.

        Returns:
            The problems of the project. Empty if the project is valid.
        """
        context = self.as_context()
        return (
            _shortcode_problems(self.shortcode, context)
            + _formats.format_problems(self.shortname, _formats.SHORTNAME, "shortname", context)
            + _longname_problems(self.longname, context)
            + _keyword_problems(self.keywords, context)
            + self.description.validate(context)
        )


def _keyword_problems(keywords: tuple[str, ...], context: ProjectContext) -> tuple[ProblemDetails, ...]:
    if not keywords:
        return (ProblemDetails(detail=MissingValue(field="keywords"), context=context),)
    return _formats.empty_item_problems(keywords, "keywords", context)


def _longname_problems(longname: str, context: ProjectContext) -> tuple[ProblemDetails, ...]:
    if empty := _formats.empty_problems(longname, "longname", context):
        return empty
    return _formats.format_problems(longname, _formats.LONGNAME, "longname", context)


def _shortcode_problems(shortcode: str, context: ProjectContext) -> tuple[ProblemDetails, ...]:
    if _formats.SHORTCODE.fullmatch(shortcode):
        return ()
    return (ProblemDetails(detail=InvalidShortcode(shortcode=shortcode), context=context),)
