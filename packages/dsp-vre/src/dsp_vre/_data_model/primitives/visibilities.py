"""
The primitives of the visibility of one class, of one property or of the files of one class.

The server holds such a visibility as a default permission. It copies the permission into each resource and each value
at their creation. Thus a write changes only the data that is created later.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING
from urllib.parse import quote

from dsp_vre._core.http import call
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.problems import VisibilityMismatch
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import refused_write
from dsp_vre._data_model.models.visibility import VisibilityTarget
from dsp_vre._data_model.primitives.data_models import read_data_models
from dsp_vre._iris import split_internal_iri
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._permissions.grants import serialise_grants
from dsp_vre._project.primitives import project_or_read
from dsp_vre._serialisation.models.project_iris import ProjectIris

if TYPE_CHECKING:
    from dsp_vre._core.models.answer import JsonObject
    from dsp_vre._core.models.results import Result
    from dsp_vre._data_model.models.problems import VisibilityProblem
    from dsp_vre._data_model.models.visibility import VisibilityDefinition
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle

_PATH = "/admin/permissions/doap"


def add_visibility(
    session: Session, shortcode: str, definition: VisibilityDefinition, *, project: ProjectHandle | None = None
) -> Result[Written, AlreadyExists | VisibilityProblem]:
    """
    Give the target its own visibility. Needs a project admin.
    If the target has one, the result is `AlreadyExists` for the same visibility, and `VisibilityMismatch` for another
    one.

    The class or the property must exist. As of December 2026, DSP-API does not check this: write the item first.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    iris = ProjectIris(server=session.server, shortcode=shortcode)
    class_name, property_name = definition.target.class_name, definition.target.property_name
    payload = {
        "forProject": found.value.iri,
        "forResourceClass": None if class_name is None else iris.name(class_name),
        "forProperty": None if property_name is None else iris.name(property_name),
        "hasPermissions": serialise_grants(definition.visibility),
    }
    answer = call(session, "POST", _PATH, payload=payload)
    if answer.ok:
        return Success(Written(context=definition.as_context()))

    def find_reason() -> AlreadyExists | VisibilityMismatch | NotFound | None:
        visibilities = read_visibilities(session, shortcode)
        if isinstance(visibilities, Success) and (grants := visibilities.value.get(definition.target)) is not None:
            is_same = definition.has_grants(grants)
            context = definition.as_context()
            return AlreadyExists(context=context) if is_same else VisibilityMismatch(context=context)
        on_server = read_data_models(session, shortcode)
        if isinstance(on_server, Failure):
            return on_server.problem
        return None if on_server.value.has(definition.item) else NotFound(context=definition.item)

    return refused_write(answer, definition.as_context(), find_reason, needs=RequiredRole.PROJECT_ADMIN)


def read_visibilities(
    session: Session, shortcode: str, *, project: ProjectHandle | None = None
) -> Result[dict[VisibilityTarget, frozenset[tuple[str, str]]], NotFound | MissingRight]:
    """
    Read what each class, each property and the files of each class grant, if they have their own visibility.
    Needs a project admin.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    answer = known_answer(call(session, "GET", f"{_PATH}/{quote(found.value.iri, safe='')}"), HTTPStatus.FORBIDDEN)
    if not answer.ok:
        context = PermissionSettingsContext(shortcode=shortcode)
        return Failure(MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN))
    permissions = answer.json().objects("default_object_access_permissions")
    return Success({target: _grants(x) for x in permissions if (target := _target(x))})


def _target(permission: JsonObject) -> VisibilityTarget | None:
    """`None` for the permission of a group, which is the visibility of the project, and for an unknown target."""
    class_iri, property_iri = permission.optional_text("forResourceClass"), permission.optional_text("forProperty")
    of_class, of_property = split_internal_iri(class_iri or ""), split_internal_iri(property_iri or "")
    is_unknown = (class_iri and not of_class) or (property_iri and not of_property)
    if is_unknown or not (of_class or of_property):
        return None
    return VisibilityTarget(
        class_name=ClassName(data_model=of_class[0], name=of_class[1]) if of_class else None,
        property_name=PropertyName(data_model=of_property[0], name=of_property[1]) if of_property else None,
    )


def _grants(permission: JsonObject) -> frozenset[tuple[str, str]]:
    return frozenset(
        (x.text("name"), x.optional_text("additionalInformation") or "") for x in permission.objects("hasPermissions")
    )
