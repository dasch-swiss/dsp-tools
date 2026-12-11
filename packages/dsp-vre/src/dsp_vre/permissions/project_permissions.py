"""The project-wide permissions: their factory and the operation. A project admin sets them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.progress import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.server.default_permissions import replace_group_doaps
from dsp_vre._create.to_parsed import restricted_view_payload
from dsp_vre._create.to_result import rejection
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import Success
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Callable

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.project_permission_settings import RestrictedView


def settings(
    *,
    visibility: Visibility = Visibility.PUBLIC,
    restricted_view: RestrictedView | None = None,
) -> ProjectPermissionSettings:
    """Build the project-wide permissions."""
    return ProjectPermissionSettings(visibility=visibility, restricted_view=restricted_view)


def set_permission_settings(
    session: Session,
    *,
    shortcode: str,
    settings: ProjectPermissionSettings,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Set the project-wide permissions. The project must exist.
    Replaces the default permissions of the groups `ProjectAdmin` and `ProjectMember`.
    The default permissions of classes and properties stay.
    Sets the restricted view if `settings` has one, else the server keeps its own.
    """
    context = PermissionSettingsContext(shortcode=shortcode)
    if problems := settings.validate(ProjectContext(shortcode=shortcode)):
        return Failure(problems=problems)
    project_client = ProjectClientLive(session.server, session.authentication)
    try:
        project_iri = project_client.get_project_iri(shortcode)
    except ProjectNotFoundError:
        return Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode=shortcode)),))
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    tracker = StepTracker(send=on_progress or ignore_event, step=ProgressStep.PERMISSIONS, total=1)
    tracker.start()
    perm_client = PermissionsClientLive(server=session.server, auth=session.authentication, project_iri=project_iri)
    try:
        if not replace_group_doaps(perm_client, _default_permissions(settings)):
            return PartialSuccess(failed=(rejection("The default permissions could not be replaced.", context),))
        if settings.restricted_view is not None:
            project_client.set_restricted_view(shortcode, restricted_view_payload(settings.restricted_view))
    except SERVER_ERRORS as error:
        return PartialSuccess(failed=(server_problem(error, session.server),))
    tracker.item_done()
    return Success(created=(CreatedItem(context=context, iri=project_iri),))


def _default_permissions(settings: ProjectPermissionSettings) -> DefaultPermissions:
    return DefaultPermissions.PRIVATE if settings.visibility == Visibility.PRIVATE else DefaultPermissions.PUBLIC
