"""The project-wide permissions: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.project_permission_settings import ProjectPermissionSettings

if TYPE_CHECKING:
    from dsp_vre._permissions.models.project_permission_settings import RestrictedView
    from dsp_vre._permissions.models.visibility import Visibility


def permission_settings(
    *,
    visibility: Visibility | None = None,
    restricted_view: RestrictedView | None = None,
) -> ProjectPermissionSettings:
    """
    Build the permission settings of a project, for
    [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings]. Give at least one setting.

    Args:
        visibility: Who can see the data of the project. `None` keeps the visibility of the project on the server.
        restricted_view: How a file with
            [`FileVisibility.LIMITED_VIEW`][dsp_vre.vre_permissions.FileVisibility] is shown. `None`
            keeps the restricted view of the project on the server.

    Returns:
        The permission settings.
    """
    return ProjectPermissionSettings(visibility=visibility, restricted_view=restricted_view)
