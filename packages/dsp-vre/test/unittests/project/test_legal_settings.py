from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.models.legal_settings import ProjectLegalSettings


def test_defaults() -> None:
    settings = ProjectLegalSettings()
    assert settings.enabled_licenses == ()
    assert settings.data_license is None
    assert settings.data_copyright_holder is None
    assert settings.default_data_authorship == ()


def test_with_values() -> None:
    settings = ProjectLegalSettings(
        enabled_licenses=(License.CC_BY_4_0,),
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=("Hilma af Klint",),
    )
    assert settings.data_license == License.CC_BY_4_0
