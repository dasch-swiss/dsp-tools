import pytest

from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre.permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre.permissions.models.project_permission_settings import RestrictedView
from dsp_vre.permissions.models.project_permission_settings import Visibility
from dsp_vre.permissions.models.project_permission_settings import Watermark
from dsp_vre.validation.validation_results import Problem


def test_defaults() -> None:
    settings = ProjectPermissionSettings()
    assert settings.visibility == Visibility.PUBLIC
    assert settings.restricted_view is None


def test_restricted_view_variant() -> None:
    settings = ProjectPermissionSettings(visibility=Visibility.PRIVATE, restricted_view=RestrictedPercent(percent=10))
    assert settings.restricted_view == RestrictedPercent(percent=10)


@pytest.mark.parametrize("percent", [1, 99])
def test_restricted_percent_valid(percent: int) -> None:
    assert ProjectPermissionSettings(restricted_view=RestrictedPercent(percent=percent)).validate() == ()


@pytest.mark.parametrize("percent", [0, 100])
def test_restricted_percent_out_of_range(percent: int) -> None:
    assert ProjectPermissionSettings(restricted_view=RestrictedPercent(percent=percent)).validate() == (
        Problem(field="restricted_view.percent", message=f"Must be from 1 to 99, not {percent}."),
    )


def test_restricted_square_not_positive() -> None:
    assert ProjectPermissionSettings(restricted_view=RestrictedSquare(max_pixels=0)).validate() == (
        Problem(field="restricted_view.max_pixels", message="Must be more than 0, not 0."),
    )


@pytest.mark.parametrize("restricted_view", [None, RestrictedSquare(max_pixels=512), Watermark()])
def test_other_restricted_views_valid(restricted_view: RestrictedView | None) -> None:
    assert ProjectPermissionSettings(restricted_view=restricted_view).validate() == ()
