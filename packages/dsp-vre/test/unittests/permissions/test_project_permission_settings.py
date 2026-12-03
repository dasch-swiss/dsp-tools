from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre.permissions.models.project_permission_settings import Visibility


def test_defaults() -> None:
    settings = ProjectPermissionSettings()
    assert settings.visibility == Visibility.PUBLIC
    assert settings.restricted_view is None


def test_restricted_view_variant() -> None:
    settings = ProjectPermissionSettings(visibility=Visibility.PRIVATE, restricted_view=RestrictedPercent(percent=10))
    assert settings.restricted_view == RestrictedPercent(percent=10)
