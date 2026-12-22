"""Sort the problems."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._models.contexts import CardinalityContext
from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import DataModelContext
from dsp_vre._models.contexts import FileVisibilityContext
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import GroupMembershipContext
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.contexts import ProjectAdminContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.contexts import ServerContext
from dsp_vre._models.contexts import UserContext
from dsp_vre._models.contexts import VisibilityContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._models.problems import ProblemDetails

# the kinds of contexts in the order of the steps of the set-up of a project
_CONTEXT_ORDER: tuple[type, ...] = (
    ServerContext,
    ProjectContext,
    LegalSettingsContext,
    PermissionSettingsContext,
    ControlledVocabularyContext,
    NodeContext,
    GroupContext,
    UserContext,
    MembershipContext,
    ProjectAdminContext,
    GroupMembershipContext,
    DataModelContext,
    PropertyName,
    ClassName,
    VisibilityContext,
    FileVisibilityContext,
    CardinalityContext,
)


def sort_problems(problems: Sequence[ProblemDetails]) -> tuple[ProblemDetails, ...]:
    """
    Sort by the context, then by the detail. A problem without context comes first.

    The contexts sort first by their kind, in the order of the set-up, then by their fields.

    Args:
        problems: The problems of one or more operations.

    Returns:
        The problems in the sorted order.
    """
    return tuple(sorted(problems, key=_sort_key))


def _sort_key(problem: ProblemDetails) -> tuple[int, str, str]:
    if problem.context is None:
        return -1, "", problem.detail.to_string()
    kind = _CONTEXT_ORDER.index(type(problem.context))
    return kind, problem.context.to_string(), problem.detail.to_string()
