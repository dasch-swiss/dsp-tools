from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre.permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre.permissions.models.project_permission_settings import Visibility
from dsp_vre.permissions.models.project_permission_settings import Watermark


def test_settings_defaults() -> None:
    assert project_permissions.settings() == ProjectPermissionSettings()


def test_settings_with_restricted_view() -> None:
    result = project_permissions.settings(visibility=Visibility.PRIVATE, restricted_view=restricted_view.watermark())
    assert result == ProjectPermissionSettings(visibility=Visibility.PRIVATE, restricted_view=Watermark())


def test_restricted_view_percent() -> None:
    assert restricted_view.percent(percent=10) == RestrictedPercent(percent=10)


def test_restricted_view_square() -> None:
    assert restricted_view.square(max_pixels=512) == RestrictedSquare(max_pixels=512)
