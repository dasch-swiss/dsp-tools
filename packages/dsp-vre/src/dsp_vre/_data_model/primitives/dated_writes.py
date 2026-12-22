"""What the primitives of a class, a property and a cardinality share: the write with the version of the data model."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

import regex

from dsp_vre._core.http import call
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import Conflict
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import ABSENT
from dsp_vre._core.refusals import refused_write
from dsp_vre._data_model.primitives.data_models import read_data_models
from dsp_vre._data_model.primitives.data_models import version_after_write
from dsp_vre._data_model.primitives.data_models import version_or_read
from dsp_vre._models.contexts import DataModelContext

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    from rdflib import Literal

    from dsp_vre._core.models.answer import Answer
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.definitions import Definition
    from dsp_vre._data_model.models.on_server import DataModelVersion
    from dsp_vre._data_model.models.problems import DatedWriteProblem
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle

# As of December 2026, DSP-API has no error code for a stale date, only this text with the status code 400.
_STALE_DATE = regex.compile(r"Ontology .+ modified")


def write_with_version(
    session: Session,
    shortcode: str,
    path: str,
    definition: Definition,
    payload: Callable[[Literal], dict[str, Any]],
    *,
    iri: str | None,
    version: DataModelVersion | None,
    project: ProjectHandle | None,
) -> Result[DataModelVersion, AlreadyExists | DatedWriteProblem]:
    """
    Write one item into its data model. The success is the next version of the data model.
    `payload` builds the request with the date of the last change. `iri` is the IRI of the item, if it has one.

    If another client changed the data model after the read of the version, the result is `Conflict`.
    The item can then also exist, or an item that it needs can be missing: these problems are more precise.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
        MalformedAnswerError: The answer has no version of the data model.
        ServerError: The server answered 5xx, and each item that the write needs exists.
    """
    current = version_or_read(session, shortcode, definition.data_model, version=version, project=project)
    if isinstance(current, Failure):
        return current
    context = definition.as_context()

    def find_reason() -> AlreadyExists | NotFound | None:
        return _find_reason(session, shortcode, definition, iri)

    try:
        answer = call(session, "POST", path, payload=payload(current.value.last_modification_date))
    except ServerError:
        if missing := _missing_in_another_data_model(definition, find_reason):
            return Failure(missing)
        raise
    if answer.ok:
        return Success(version_after_write(answer, session, shortcode, definition.data_model))
    if _is_stale(answer):
        return Failure(find_reason() or Conflict(context=context))
    return refused_write(answer, context, find_reason, rejections=ABSENT, needs=RequiredRole.PROJECT_ADMIN)


def _is_stale(answer: Answer) -> bool:
    return answer.status == HTTPStatus.BAD_REQUEST and _STALE_DATE.search(answer.message()) is not None


def _missing_in_another_data_model(
    definition: Definition, find_reason: Callable[[], AlreadyExists | NotFound | None]
) -> NotFound | None:
    """
    As of December 2026, DSP-API answers 500 if an item refers to a data model that does not exist.
    It did not write the item then.
    """
    if all(x.data_model == definition.data_model for x in definition.references):
        return None
    reason = find_reason()
    return reason if isinstance(reason, NotFound) else None


def _find_reason(
    session: Session, shortcode: str, definition: Definition, iri: str | None
) -> AlreadyExists | NotFound | None:
    found = read_data_models(session, shortcode)
    if isinstance(found, Failure):
        return found.problem
    context = definition.as_context()
    if found.value.has(context):
        return AlreadyExists(context=context, iri=iri)
    needed = (DataModelContext(data_model=definition.data_model), *definition.references)
    return next((NotFound(context=x) for x in needed if not found.value.has(x)), None)
