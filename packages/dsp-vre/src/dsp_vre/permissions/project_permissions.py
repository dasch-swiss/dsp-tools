"""Factories for the project-wide permissions. A project admin sets them."""

from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedView
from dsp_vre.permissions.models.project_permission_settings import Visibility


def settings(
    *,
    visibility: Visibility = Visibility.PUBLIC,
    restricted_view: RestrictedView | None = None,
) -> ProjectPermissionSettings:
    """
    Build the project-wide permissions.

    `restricted_view=None` keeps the server default.
    """
    return ProjectPermissionSettings(visibility=visibility, restricted_view=restricted_view)
