"""Factories for the legal settings of a project. A project admin sets them."""

from collections.abc import Sequence

from dsp_vre.project.models.legal_settings import License
from dsp_vre.project.models.legal_settings import ProjectLegalSettings
from dsp_vre.utils.sequences import to_tuple


def settings(
    *,
    enabled_licenses: Sequence[License] = (),
    data_license: License | None = None,
    data_copyright_holder: str | None = None,
    default_data_authorship: Sequence[str] = (),
) -> ProjectLegalSettings:
    """Build the legal settings of a project."""
    return ProjectLegalSettings(
        enabled_licenses=to_tuple(enabled_licenses),
        data_license=data_license,
        data_copyright_holder=data_copyright_holder,
        default_data_authorship=to_tuple(default_data_authorship),
    )
