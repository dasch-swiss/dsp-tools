"""
What a refusal of a write means. Only the primitives use these functions.

The status code alone does not tell why the server refused a write: it answers 403 also for a missing project, and 400
also for an item that exists. Thus a primitive writes first, and reads after a refusal, until the problem is precise.
If the server also refuses this read, the meaning of the first answer stays.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING
from urllib.parse import quote

from dsp_vre._core.http import call
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._models.contexts import ProjectContext

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Collection

    from dsp_vre._core.models.answer import Answer
    from dsp_vre._core.models.answer import JsonObject
    from dsp_vre._core.models.problems import RequiredRole
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.session import Session

# the server answers 400 for an identifier that no item can have, for example the shortcode `99`
ABSENT = (HTTPStatus.BAD_REQUEST, HTTPStatus.NOT_FOUND)


def refused_write[P: Problem](
    answer: Answer,
    context: Context,
    find_reason: Callable[[], P | None],
    *,
    rejections: Collection[int] = (HTTPStatus.BAD_REQUEST,),
    needs: RequiredRole | None = None,
) -> Failure[P | MissingRight | Rejected]:
    """
    The problem of a write that the server refused. `find_reason` reads a more precise problem from the server.
    If it finds none, a 403 is `MissingRight`, and a status in `rejections` is `Rejected`.
    `needs` is the role that the route needs, if the primitive knows it.

    Raises:
        UnexpectedStatusError: The answer has another status. The function does not call `find_reason` then.
    """
    problem: MissingRight | Rejected
    if answer.status == HTTPStatus.FORBIDDEN:
        problem = MissingRight(context=context, needs=needs)
    elif answer.status in rejections:
        problem = Rejected(context=context, reason=answer.message())
    else:
        raise UnexpectedStatusError(answer.to_string())
    return Failure(find_reason() or problem)


def refused_create(
    answer: Answer, context: Context, find_iri: Callable[[], str | None], *, needs: RequiredRole | None = None
) -> Failure[AlreadyExists | MissingRight | Rejected]:
    """
    The problem of a create that the server refused. `find_iri` reads the IRI of the item, if the item exists.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """

    def find_existing() -> AlreadyExists | None:
        iri = find_iri()
        return AlreadyExists(context=context, iri=iri) if iri else None

    return refused_write(answer, context, find_existing, needs=needs)


def refused_in_project(
    session: Session, shortcode: str, answer: Answer, context: Context, *, needs: RequiredRole | None = None
) -> Failure[NotFound | MissingRight | Rejected]:
    """
    The problem of a write in a project that the server refused. The project can be missing.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """

    def find_missing_project() -> NotFound | None:
        is_absent = explaining_read(session, project_path(shortcode)).status in ABSENT
        return NotFound(context=ProjectContext(shortcode=shortcode)) if is_absent else None

    return refused_write(answer, context, find_missing_project, rejections=ABSENT, needs=needs)


def explaining_read(session: Session, path: str) -> Answer:
    """
    Read after a refusal. The answer is a success, a status in `ABSENT`, or a 403.

    Raises:
        UnexpectedStatusError: The answer has another status.
    """
    return known_answer(call(session, "GET", path), *ABSENT, HTTPStatus.FORBIDDEN)


def known_answer(answer: Answer, *accepted: int) -> Answer:
    """
    The answer to a read, if it is a success or has an accepted status.

    Raises:
        UnexpectedStatusError: The answer has another status.
    """
    if answer.ok or answer.status in accepted:
        return answer
    raise UnexpectedStatusError(answer.to_string())


def project_fields(session: Session, shortcode: str) -> Result[JsonObject, NotFound]:
    """
    Read the project as the server describes it.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    answer = known_answer(call(session, "GET", project_path(shortcode)), *ABSENT)
    if answer.ok:
        return Success(answer.json().nested("project"))
    return Failure(NotFound(context=ProjectContext(shortcode=shortcode)))


def project_path(shortcode: str) -> str:
    """The route of the project, which also starts the routes of its settings."""
    return f"/admin/projects/shortcode/{quote(shortcode, safe='')}"
