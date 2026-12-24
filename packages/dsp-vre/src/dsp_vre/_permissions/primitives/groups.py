"""The primitives of the custom groups: each function creates one group, or reads the groups of a project."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from dsp_vre._core.http import call
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import refused_in_project
from dsp_vre._permissions.models.handles import GroupHandles
from dsp_vre._project.primitives import project_or_read
from dsp_vre._serialisation import to_parsed
from dsp_vre._serialisation.project import serialise_one_group

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._permissions.models.problems import GroupProblem
    from dsp_vre._permissions.models.users import Group
    from dsp_vre._project.models.handle import ProjectHandle


def create_group(
    session: Session, shortcode: str, group: Group, *, project: ProjectHandle | None = None
) -> Result[Created, AlreadyExists | GroupProblem]:
    """
    Create the custom group in the project. Needs a project admin.
    A group exists if a group of the project has its name. A name that a group of another project has is `Rejected`,
    because the server accepts each name only one time.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    handle = found.value
    context = group.as_context()
    parsed = to_parsed.parsed_group(group)
    answer = call(session, "POST", "/admin/groups", payload=serialise_one_group(parsed, handle.iri))
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("group", "id")))
    if answer.status in (HTTPStatus.BAD_REQUEST, HTTPStatus.FORBIDDEN):
        iri = _group_iris(session, handle).get(group.name)
        if iri is not None:
            return Failure(AlreadyExists(context=context, iri=iri))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def read_groups(
    session: Session, shortcode: str, *, project: ProjectHandle | None = None
) -> Result[GroupHandles, NotFound]:
    """
    Read the handles of all custom groups of the project. Needs no right.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    iris = _group_iris(session, found.value)
    return Success(GroupHandles(server=session.server, shortcode=shortcode, iris=iris))


def _group_iris(session: Session, project: ProjectHandle) -> dict[str, str]:
    """The server finds a group only by its IRI. Thus this reads the groups of all projects."""
    groups = known_answer(call(session, "GET", "/admin/groups")).json().objects("groups")
    return {x.text("name"): x.text("id") for x in groups if x.text("project", "id") == project.iri}
