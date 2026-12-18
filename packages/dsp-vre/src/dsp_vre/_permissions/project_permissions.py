"""The project-wide permissions: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._permissions.models.project_permission_settings import RestrictedView


def permission_settings(
    *,
    visibility: Visibility = Visibility.PUBLIC,
    restricted_view: RestrictedView | None = None,
) -> ProjectPermissionSettings:
    """
    Build the permission settings of a project, for
    [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings].

    Args:
        visibility: Who can see the data of the project.
        restricted_view: How a file with
            [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] is shown. `None`
            keeps the restricted view of the project on the server.

    Returns:
        The permission settings.
    """
    return ProjectPermissionSettings(visibility=visibility, restricted_view=restricted_view)
