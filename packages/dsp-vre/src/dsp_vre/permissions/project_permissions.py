"""The project-wide permissions: their factory and the operation. A project admin sets them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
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


def set_permission_settings(session: Session, *, shortcode: str, settings: ProjectPermissionSettings) -> Result:
    """Set the project-wide permissions."""
    raise NotImplementedError
