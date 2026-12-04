import pytest

from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import InvalidRestrictedView
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre.permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre.permissions.models.project_permission_settings import Watermark
from dsp_vre.permissions.models.visibility import Visibility

PARENT = ProjectContext(shortcode="0854")
CONTEXT = PermissionSettingsContext(shortcode="0854")


def test_restricted_view_factories() -> None:
    assert restricted_view.percent(percent=10) == RestrictedPercent(percent=10)
    assert restricted_view.square(max_pixels=512) == RestrictedSquare(max_pixels=512)
    assert restricted_view.watermark() == Watermark()


def test_settings_factory() -> None:
    result = project_permissions.settings(visibility=Visibility.PRIVATE, restricted_view=Watermark())
    assert result == ProjectPermissionSettings(visibility=Visibility.PRIVATE, restricted_view=Watermark())


def test_bool_for_percent_raises() -> None:
    with pytest.raises(TypeError, match="percent expects int"):
        RestrictedPercent(percent=True)


def test_wrong_type_for_max_pixels_raises() -> None:
    with pytest.raises(TypeError, match="max_pixels expects int"):
        RestrictedSquare(max_pixels="512")  # type: ignore[arg-type]


def test_settings_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)visibility expects.*restricted_view expects"):
        ProjectPermissionSettings(visibility="PRIVATE", restricted_view=10)  # type: ignore[arg-type]


@pytest.mark.parametrize("percent", [1, 99])
def test_percent_in_range(percent: int) -> None:
    assert RestrictedPercent(percent=percent).validate() == ()


@pytest.mark.parametrize("percent", [0, 100])
def test_percent_out_of_range(percent: int) -> None:
    expected = (ProblemDetails(detail=InvalidRestrictedView(value=percent), context=CONTEXT),)
    assert RestrictedPercent(percent=percent).validate(CONTEXT) == expected


def test_square_in_range() -> None:
    assert RestrictedSquare(max_pixels=1).validate() == ()


def test_square_out_of_range() -> None:
    assert RestrictedSquare(max_pixels=0).validate() == (ProblemDetails(detail=InvalidRestrictedView(value=0)),)


def test_watermark_has_no_problems() -> None:
    assert Watermark().validate(CONTEXT) == ()


def test_default_settings_have_no_problems() -> None:
    assert ProjectPermissionSettings().validate(PARENT) == ()


def test_settings_pass_their_context_to_the_restricted_view() -> None:
    settings = ProjectPermissionSettings(restricted_view=RestrictedSquare(max_pixels=-1))
    assert settings.validate(PARENT) == (ProblemDetails(detail=InvalidRestrictedView(value=-1), context=CONTEXT),)


def test_settings_without_parent_have_no_context() -> None:
    settings = ProjectPermissionSettings(restricted_view=RestrictedPercent(percent=0))
    assert settings.validate() == (ProblemDetails(detail=InvalidRestrictedView(value=0)),)
