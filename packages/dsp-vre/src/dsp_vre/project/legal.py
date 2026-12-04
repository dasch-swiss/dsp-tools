"""The legal settings of a project: their factory and the operation. A project admin sets them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.project.models.legal_settings import License
    from dsp_vre.project.models.legal_settings import ProjectLegalSettings


def settings(
    *,
    enabled_licenses: Sequence[License] = (),
    data_license: License | None = None,
    data_copyright_holder: str | None = None,
    default_data_authorship: Sequence[str] = (),
) -> ProjectLegalSettings:
    """Build the legal settings of a project."""
    raise NotImplementedError


def set_legal_settings(session: Session, *, shortcode: str, settings: ProjectLegalSettings) -> Result:
    """Set the legal settings of the project. Adds the copyright holder to the allowed ones first."""
    raise NotImplementedError
