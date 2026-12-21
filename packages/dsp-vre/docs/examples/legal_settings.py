from dsp_vre import vre_project

legal_settings = vre_project.legal_settings(
    enabled_media_licenses=[vre_project.License.CC_BY_4_0, vre_project.License.CC_0_1_0],
    data_license=vre_project.License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
)
