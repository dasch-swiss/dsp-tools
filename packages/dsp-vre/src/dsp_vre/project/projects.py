"""The project: its factory and its creation. A system admin creates the project."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.progress import ignore_event
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Success
from dsp_vre.project.models.project import Project

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Description


def project(
    *,
    shortcode: str,
    shortname: str,
    longname: str,
    description: Description,
    keywords: Sequence[str] = (),
) -> Project:
    """Build a project."""
    return Project(
        shortcode=shortcode,
        shortname=shortname,
        longname=longname,
        description=description,
        keywords=to_tuple(keywords, "keywords"),
    )


def create_project(
    session: Session, *, project: Project, on_progress: Callable[[ProgressEvent], None] | None = None
) -> Result:
    """
    Create the project on the server. Needs a system admin.
    Writes no legal settings and no permission settings: the server defaults stay.
    A project with the shortcode on the server is a `Failure` with `AlreadyExists`.
    """
    if problems := project.validate():
        return Failure(problems=problems)
    try:
        created = writes.new_project(project, None, session, on_progress or ignore_event)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if isinstance(created, Failure):
        return created
    _, step = created
    return Success(created=step.created)
