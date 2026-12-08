"""The features of the input that the server code of `dsp-tools create` cannot write."""

from __future__ import annotations

from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.classes import PlainClass
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.problem_types import NotSupportedYet
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility


def unsupported_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    return (
        _membership_problems(project_input)
        + _restricted_view_problems(project_input)
        + tuple(problem for cls in project_input.classes for problem in _class_problems(cls))
    )


def _membership_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    return tuple(
        _problem("the role READ", MembershipContext(shortcode=project_input.shortcode, username=x.username))
        for x in project_input.memberships
        if x.role == ProjectRole.READ
    )


def _restricted_view_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    settings = project_input.permission_settings
    if settings is None or settings.restricted_view is None:
        return ()
    return (_problem("a restricted view", PermissionSettingsContext(shortcode=project_input.shortcode)),)


def _class_problems(cls: ResourceClass) -> tuple[ProblemDetails, ...]:
    features = [
        f"the private cardinality of {x.property_name.to_string()}"
        for x in cls.cardinalities
        if x.visibility == Visibility.PRIVATE
    ]
    if not isinstance(cls, PlainClass):
        if cls.file_visibility == FileVisibility.PRIVATE:
            features.append("the file visibility PRIVATE")
        if cls.visibility == Visibility.PRIVATE:
            features.append("a private class with a file")
    if isinstance(cls, ImageClass) and cls.part_of is not None:
        features.append("part_of")
    return tuple(_problem(feature, cls.name) for feature in features)


def _problem(feature: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=NotSupportedYet(feature=feature), context=context)
