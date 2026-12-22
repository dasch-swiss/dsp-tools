"""The primitives of the project: each function does one write, or reads what a write needs."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import project_fields
from dsp_vre._project.models.handle import ProjectHandle

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session


def read_project(session: Session, shortcode: str) -> Result[ProjectHandle, NotFound]:
    """
    Read the handle of the project, for the writes that take it.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    project = project_fields(session, shortcode)
    if isinstance(project, Failure):
        return project
    return Success(ProjectHandle(server=session.server, shortcode=shortcode, iri=project.value.text("id")))
