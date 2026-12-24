"""
The primitives of the permission settings of a project: each function does one write, or reads what a write needs.

The server holds a visibility as a default permission. It copies the permission into each resource and each value at
their creation. Thus a write changes only the data that is created later.

A project can have one default permission for its members, and one for its admins. The second one goes before the
visibility of a class or a property. As long as a project has it, the data of an admin does not follow the visibility.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

from dsp_vre._constants import KNOWN_USER
from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import PROJECT_MEMBER
from dsp_vre._constants import UNKNOWN_USER
from dsp_vre._core.http import call
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import project_path
from dsp_vre._core.refusals import refused_in_project
from dsp_vre._models.contexts import PermissionSetting
from dsp_vre._models.contexts import PermissionSettingsContext
from dsp_vre._permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre._permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._permissions.models.visibility_on_server import VisibilityOnServer
from dsp_vre._project.primitives import read_project

if TYPE_CHECKING:
    from dsp_vre._core.models.answer import Answer
    from dsp_vre._core.models.answer import JsonObject
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._permissions.models.problems import PermissionSettingsProblem
    from dsp_vre._permissions.models.project_permission_settings import RestrictedView

_PERMISSIONS = "/admin/permissions"

# the pairs of a permission and a group: `CR` changes the rights, `D` deletes, `V` views
_PRIVATE = (("CR", PROJECT_ADMIN), ("D", PROJECT_MEMBER))
_GRANTS = {
    Visibility.PRIVATE: _PRIVATE,
    Visibility.PUBLIC: (*_PRIVATE, ("V", KNOWN_USER), ("V", UNKNOWN_USER)),
}


def read_visibility(session: Session, shortcode: str) -> Result[VisibilityOnServer, NotFound | MissingRight]:
    """
    Read where the server holds the visibility of the project, for the writes that take it. Needs a project admin.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    project = read_project(session, shortcode)
    if isinstance(project, Failure):
        return project
    path = f"{_PERMISSIONS}/doap/{quote(project.value.iri, safe='')}"
    answer = known_answer(call(session, "GET", path), HTTPStatus.FORBIDDEN)
    if not answer.ok:
        context = PermissionSettingsContext(shortcode=shortcode)
        return Failure(MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN))
    permissions = answer.json().objects("default_object_access_permissions")
    return Success(
        VisibilityOnServer(
            project=project.value,
            member_permission_iri=_iri_for_group(permissions, PROJECT_MEMBER),
            admin_permission_iri=_iri_for_group(permissions, PROJECT_ADMIN),
        )
    )


def set_project_visibility(
    session: Session, shortcode: str, visibility: Visibility, *, on_server: VisibilityOnServer | None = None
) -> Result[Written, PermissionSettingsProblem]:
    """
    Replace the visibility of the project. Needs a system admin.
    If the project has no visibility, the primitive creates it. This needs only a project admin.
    The server also accepts the visibility that the project has, and does not tell the difference.

    If another user replaced the visibility after the read of `on_server`, the result is `Rejected`.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = PermissionSettingsContext(shortcode=shortcode, setting=PermissionSetting.VISIBILITY)
    found = _given_or_read(session, context, on_server)
    if isinstance(found, Failure):
        return found
    answer = _write_visibility(session, found.value, visibility)
    if answer.ok:
        return Success(Written(context=context))
    needs = RequiredRole.SYSTEM_ADMIN if found.value.member_permission_iri else RequiredRole.PROJECT_ADMIN
    return refused_in_project(session, shortcode, answer, context, needs=needs)


def remove_admin_visibility(
    session: Session, shortcode: str, *, on_server: VisibilityOnServer | None = None
) -> Result[Written, PermissionSettingsProblem]:
    """
    Remove the separate visibility of the data that an admin creates. Needs a system admin.
    This data then has the visibility of its class, its property or the project.
    If the project has no admin visibility, the primitive writes nothing, and the result is also `Written`.

    If another user removed the admin visibility after the read of `on_server`, the result is `Rejected`.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = PermissionSettingsContext(shortcode=shortcode, setting=PermissionSetting.ADMIN_VISIBILITY)
    found = _given_or_read(session, context, on_server)
    if isinstance(found, Failure):
        return found
    if found.value.admin_permission_iri is None:
        return Success(Written(context=context))
    answer = call(session, "DELETE", f"{_PERMISSIONS}/{quote(found.value.admin_permission_iri, safe='')}")
    if answer.ok:
        return Success(Written(context=context))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.SYSTEM_ADMIN)


def set_restricted_view(
    session: Session, shortcode: str, restricted_view: RestrictedView
) -> Result[Written, PermissionSettingsProblem]:
    """
    Replace the restricted view of the project. Needs a project admin.
    The server also accepts the restricted view that the project has, and does not tell the difference.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = PermissionSettingsContext(shortcode=shortcode, setting=PermissionSetting.RESTRICTED_VIEW)
    path = f"{project_path(shortcode)}/RestrictedViewSettings"
    answer = call(session, "POST", path, payload=_serialise_restricted_view(restricted_view))
    if answer.ok:
        return Success(Written(context=context))
    return refused_in_project(session, shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def _iri_for_group(permissions: tuple[JsonObject, ...], group: str) -> str | None:
    return next((x.text("iri") for x in permissions if x.optional_text("forGroup") == group), None)


def _given_or_read(
    session: Session, context: PermissionSettingsContext, on_server: VisibilityOnServer | None
) -> Result[VisibilityOnServer, NotFound | MissingRight]:
    """
    The known value that the caller of a primitive passed. Read it if there is none, or if it is of another project.
    A refused read is a problem of the write `context`, which needs a system admin.
    """
    if on_server and (on_server.project.server, on_server.project.shortcode) == (session.server, context.shortcode):
        return Success(on_server)
    found = read_visibility(session, context.shortcode)
    if isinstance(found, Failure) and isinstance(found.problem, MissingRight):
        return Failure(MissingRight(context=context, needs=RequiredRole.SYSTEM_ADMIN))
    return found


def _write_visibility(session: Session, on_server: VisibilityOnServer, visibility: Visibility) -> Answer:
    grants = [
        {"additionalInformation": group, "name": name, "permissionCode": None} for name, group in _GRANTS[visibility]
    ]
    if on_server.member_permission_iri:
        path = f"{_PERMISSIONS}/doap/{quote(on_server.member_permission_iri, safe='')}"
        return call(session, "PUT", path, payload={"hasPermissions": grants})
    payload = {"forGroup": PROJECT_MEMBER, "forProject": on_server.project.iri, "hasPermissions": grants}
    return call(session, "POST", f"{_PERMISSIONS}/doap", payload=payload)


def _serialise_restricted_view(view: RestrictedView) -> dict[str, Any]:
    """The request of the server: a IIIF size or a watermark."""
    match view:
        case RestrictedPercent():
            return {"size": f"pct:{view.percent}"}
        case RestrictedSquare():
            return {"size": f"!{view.max_pixels},{view.max_pixels}"}
        case _:
            return {"watermark": True}
