"""Custom groups of a project: their factory and the operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.operation import write_to_project
from dsp_vre._sequences import to_tuple
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.permissions.models.users import Group

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Description


def group(*, name: str, description: Description) -> Group:
    """Build a custom group."""
    return Group(name=name, description=description)


def add_group(
    session: Session,
    *,
    shortcode: str,
    groups: Group | Sequence[Group],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Create one or more custom groups in the project. The project must exist.
    A group whose name is in the project exists: the result reports it as skipped.
    """
    items = (groups,) if isinstance(groups, Group) else to_tuple(groups, "groups")
    project_input = ProjectInput(shortcode=shortcode, groups=items)
    return write_to_project(session, project_input, lambda ctx: [writes.groups(ctx)[0]], on_progress)
