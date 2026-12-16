"""The features of the input that the server code of `dsp-tools create` cannot write."""

from __future__ import annotations

from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.classes import ResourceClass
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import Context
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.problem_types import NotSupportedYet
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._permissions.models.users import ProjectRole
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility


def unsupported_problems(project_input: ProjectInput) -> tuple[ProblemDetails[NotSupportedYet], ...]:
    return _membership_problems(project_input) + tuple(
        problem for cls in project_input.classes for problem in _class_problems(cls)
    )


def _membership_problems(project_input: ProjectInput) -> tuple[ProblemDetails[NotSupportedYet], ...]:
    return tuple(
        _problem("the role READ", MembershipContext(shortcode=project_input.shortcode, username=x.user.username))
        for x in project_input.memberships
        if x.role == ProjectRole.READ
    )


def _class_problems(cls: ResourceClass) -> tuple[ProblemDetails[NotSupportedYet], ...]:
    features = [
        f"the private cardinality of {x.property_name.to_string()}"
        for x in cls.cardinalities
        if x.visibility == Visibility.PRIVATE
    ]
    if not isinstance(cls, PlainClass):
        if cls.file_visibility == FileVisibility.PRIVATE:
            features.append("the file visibility PRIVATE")
    return tuple(_problem(feature, cls.name) for feature in features)


def _problem(feature: str, context: Context) -> ProblemDetails[NotSupportedYet]:
    return ProblemDetails(detail=NotSupportedYet(feature=feature), context=context)
