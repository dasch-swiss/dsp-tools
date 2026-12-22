"""The legal settings of a project: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._project.models.legal_settings import ProjectLegalSettings
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._project.models.legal_settings import License


def legal_settings(
    *,
    enabled_media_licenses: Sequence[License] = (),
    data_license: License | None = None,
    data_copyright_holder: str | None = None,
    default_data_authorship: Sequence[str] = (),
) -> ProjectLegalSettings:
    """
    Build the legal settings for [`create_project`][dsp_vre.vre_project.create_project],
    [`create_or_skip_project`][dsp_vre.vre_project.create_or_skip_project] and
    [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings]. The operations that create a project
    write the settings only for a project that the call created.

    A setting that you give replaces the value on the server. Omit a setting to leave the server value unchanged.
    You cannot delete a value.

    Args:
        enabled_media_licenses: All licenses that the files of the project can have. The operation disables each other
            license.
        data_license: The license of the data of the project. It must be a Creative Commons license:
            `CC_BY_4_0`, `CC_BY_SA_4_0`, `CC_BY_NC_4_0`, `CC_BY_NC_SA_4_0`, `CC_BY_ND_4_0` or `CC_BY_NC_ND_4_0`.
            It does not need to be in `enabled_media_licenses`.
        data_copyright_holder: The copyright holder of the data of the project.
        default_data_authorship: The default authors of the data of the project.

    Returns:
        The legal settings.
    """
    return ProjectLegalSettings(
        enabled_media_licenses=to_tuple(enabled_media_licenses, "enabled_media_licenses"),
        data_license=data_license,
        data_copyright_holder=data_copyright_holder,
        default_data_authorship=to_tuple(default_data_authorship, "default_data_authorship"),
    )
