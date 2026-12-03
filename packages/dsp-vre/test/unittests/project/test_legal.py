from dsp_vre.project import legal
from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.models.legal_settings import ProjectLegalSettings


def test_settings_converts_sequences_to_tuples() -> None:
    result = legal.settings(
        enabled_licenses=[License.CC_BY_4_0],
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=["Hilma af Klint"],
    )
    assert result == ProjectLegalSettings(
        enabled_licenses=(License.CC_BY_4_0,),
        data_license=License.CC_BY_4_0,
        data_copyright_holder="University of Basel",
        default_data_authorship=("Hilma af Klint",),
    )


def test_settings_defaults() -> None:
    assert legal.settings() == ProjectLegalSettings()
