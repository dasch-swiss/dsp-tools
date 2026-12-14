import pytest

from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import DataLicenseNotEnabled
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.project import legal
from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.models.legal_settings import ProjectLegalSettings

PARENT = ProjectContext(shortcode="0854")
CONTEXT = LegalSettingsContext(shortcode="0854")


def test_factory_converts_sequences() -> None:
    result = legal.settings(
        enabled_media_licenses=[License.CC_BY_4_0],
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=["Hilma af Klint"],
    )
    expected = ProjectLegalSettings(
        enabled_media_licenses=(License.CC_BY_4_0,),
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=("Hilma af Klint",),
    )
    assert result == expected


def test_factory_string_for_authorship_raises() -> None:
    with pytest.raises(TypeError, match="default_data_authorship expects"):
        legal.settings(default_data_authorship="Hilma af Klint")


def test_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)enabled_media_licenses expects.*data_license expects"):
        ProjectLegalSettings(enabled_media_licenses=("CC_BY_4_0",), data_license="CC_BY_4_0")  # type: ignore[arg-type]


def test_default_settings_have_no_problems() -> None:
    assert ProjectLegalSettings().validate(PARENT) == ()


def test_data_license_in_enabled_media_licenses() -> None:
    settings = ProjectLegalSettings(enabled_media_licenses=(License.CC_BY_4_0,), data_license=License.CC_BY_4_0)
    assert settings.validate(PARENT) == ()


def test_data_license_without_enabled_media_licenses() -> None:
    assert ProjectLegalSettings(data_license=License.CC_BY_4_0).validate(PARENT) == ()


def test_data_license_not_enabled() -> None:
    settings = ProjectLegalSettings(enabled_media_licenses=(License.CC_0_1_0,), data_license=License.CC_BY_4_0)
    expected = (ProblemDetails(detail=DataLicenseNotEnabled(data_license=License.CC_BY_4_0), context=CONTEXT),)
    assert settings.validate(PARENT) == expected


def test_empty_texts() -> None:
    settings = ProjectLegalSettings(data_copyright_holder=" ", default_data_authorship=("Hilma af Klint", ""))
    expected = (
        ProblemDetails(detail=EmptyValue(field="data_copyright_holder"), context=CONTEXT),
        ProblemDetails(detail=EmptyValue(field="default_data_authorship"), context=CONTEXT),
    )
    assert settings.validate(PARENT) == expected


def test_without_parent_the_problems_have_no_context() -> None:
    settings = ProjectLegalSettings(data_copyright_holder="")
    assert settings.validate() == (ProblemDetails(detail=EmptyValue(field="data_copyright_holder")),)
