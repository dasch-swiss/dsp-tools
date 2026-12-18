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
    Build the legal settings of a project.

    Args:
        enabled_media_licenses: The licenses that the project enables for its files.
        data_license: The license of the data of the project. It must be in `enabled_media_licenses`, if they are given.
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
