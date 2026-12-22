import pytest

from dsp_vre import vre_project
from dsp_vre.vre_project import License
from dsp_vre.vre_project import ProjectLegalSettings
from dsp_vre.vre_results import DataLicenseNotCreativeCommons
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import LegalSettingsContext
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext

PARENT = ProjectContext(shortcode="0854")
CONTEXT = LegalSettingsContext(shortcode="0854")


def test_factory_converts_sequences() -> None:
    result = vre_project.legal_settings(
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
        vre_project.legal_settings(default_data_authorship="Hilma af Klint")


def test_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)enabled_media_licenses expects.*data_license expects"):
        ProjectLegalSettings(enabled_media_licenses=("CC_BY_4_0",), data_license="CC_BY_4_0")  # type: ignore[arg-type]


def test_default_settings_have_no_problems() -> None:
    assert ProjectLegalSettings().validate(PARENT) == ()


CC_LICENSES = [
    License.CC_BY_4_0,
    License.CC_BY_SA_4_0,
    License.CC_BY_NC_4_0,
    License.CC_BY_NC_SA_4_0,
    License.CC_BY_ND_4_0,
    License.CC_BY_NC_ND_4_0,
]


@pytest.mark.parametrize("data_license", CC_LICENSES)
def test_creative_commons_data_license_is_valid(data_license: License) -> None:
    assert ProjectLegalSettings(data_license=data_license).validate(PARENT) == ()


@pytest.mark.parametrize("data_license", [x for x in License if x not in CC_LICENSES])
def test_other_data_license_is_invalid(data_license: License) -> None:
    expected = (ProblemDetails(detail=DataLicenseNotCreativeCommons(data_license=data_license), context=CONTEXT),)
    assert ProjectLegalSettings(data_license=data_license).validate(PARENT) == expected


def test_data_license_does_not_need_to_be_an_enabled_media_license() -> None:
    settings = ProjectLegalSettings(enabled_media_licenses=(License.CC_0_1_0,), data_license=License.CC_BY_4_0)
    assert settings.validate(PARENT) == ()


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
