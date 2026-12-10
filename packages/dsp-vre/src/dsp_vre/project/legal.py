"""The legal settings of a project: their factory and the operation. A project admin sets them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.project.models.legal_settings import ProjectLegalSettings

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.project.models.legal_settings import License


def settings(
    *,
    enabled_media_licenses: Sequence[License] = (),
    data_license: License | None = None,
    data_copyright_holder: str | None = None,
    default_data_authorship: Sequence[str] = (),
) -> ProjectLegalSettings:
    """Build the legal settings of a project."""
    return ProjectLegalSettings(
        enabled_media_licenses=to_tuple(enabled_media_licenses, "enabled_media_licenses"),
        data_license=data_license,
        data_copyright_holder=data_copyright_holder,
        default_data_authorship=to_tuple(default_data_authorship, "default_data_authorship"),
    )


def set_legal_settings(session: Session, *, shortcode: str, settings: ProjectLegalSettings) -> Result:
    """Set the legal settings of the project. Adds the copyright holder to the allowed ones first."""
    raise NotImplementedError
