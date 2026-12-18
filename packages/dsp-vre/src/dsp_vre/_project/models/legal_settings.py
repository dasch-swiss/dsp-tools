"""The legal settings of a project: its licenses, data license and copyright holder."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._models.problem_types import DataLicenseNotEnabled
from dsp_vre._models.problem_types import LegalSettingsProblem
from dsp_vre._models.problems import ProblemDetails

if TYPE_CHECKING:
    from dsp_vre._models.contexts import ProjectContext


class License(Enum):
    """
    The licenses that the server supports.

    Attributes:
        CC_BY_4_0: Creative Commons Attribution 4.0.
        CC_BY_SA_4_0: Creative Commons Attribution-ShareAlike 4.0.
        CC_BY_NC_4_0: Creative Commons Attribution-NonCommercial 4.0.
        CC_BY_NC_SA_4_0: Creative Commons Attribution-NonCommercial-ShareAlike 4.0.
        CC_BY_ND_4_0: Creative Commons Attribution-NoDerivatives 4.0.
        CC_BY_NC_ND_4_0: Creative Commons Attribution-NonCommercial-NoDerivatives 4.0.
        CC_0_1_0: CC0 1.0 Universal.
        CC_PDM_1_0: Public Domain Mark 1.0 Universal.
        AI_GENERATED: AI-generated content, not protected by copyright.
        UNKNOWN: Unknown license. Ask the copyright holder for permission.
        PUBLIC_DOMAIN: Public domain, not protected by copyright.
        BORIS: BORIS Standard License.
        OPEN_LICENCE_2_0: Licence Ouverte 2.0.
        NOC_NC_1_0: Rightsstatements.org: No Copyright - Non-Commercial Use Only.
    """

    CC_BY_4_0 = auto()
    CC_BY_SA_4_0 = auto()
    CC_BY_NC_4_0 = auto()
    CC_BY_NC_SA_4_0 = auto()
    CC_BY_ND_4_0 = auto()
    CC_BY_NC_ND_4_0 = auto()
    CC_0_1_0 = auto()
    CC_PDM_1_0 = auto()
    AI_GENERATED = auto()
    UNKNOWN = auto()
    PUBLIC_DOMAIN = auto()
    BORIS = auto()
    OPEN_LICENCE_2_0 = auto()
    NOC_NC_1_0 = auto()


@dataclass(frozen=True, kw_only=True)
class ProjectLegalSettings:
    """
    The legal settings of a project. A project admin sets them.

    Attributes:
        enabled_media_licenses: The licenses that the project enables for its files.
        data_license: The license of the data of the project. It must be in `enabled_media_licenses`, if they are given.
        data_copyright_holder: The copyright holder of the data of the project.
        default_data_authorship: The default authors of the data of the project.
    """

    enabled_media_licenses: tuple[License, ...] = ()
    data_license: License | None = None
    data_copyright_holder: str | None = None
    default_data_authorship: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        errors = [
            tuple_type_error(self.enabled_media_licenses, License, "enabled_media_licenses"),
            type_error(self.data_license, License | None, "data_license"),
            type_error(self.data_copyright_holder, str | None, "data_copyright_holder"),
            tuple_type_error(self.default_data_authorship, str, "default_data_authorship"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails[LegalSettingsProblem], ...]:
        """
        Check the legal settings.

        Args:
            parent: The context of the project. The context of the problems has its shortcode. Without it, it is `None`.

        Returns:
            The problems of the legal settings. Empty if the legal settings are valid.
        """
        context = None if parent is None else LegalSettingsContext(shortcode=parent.shortcode)
        return (
            _data_license_problems(self.enabled_media_licenses, self.data_license, context)
            + _formats.empty_problems(self.data_copyright_holder, "data_copyright_holder", context)
            + _formats.empty_item_problems(self.default_data_authorship, "default_data_authorship", context)
        )


def _data_license_problems(
    enabled_media_licenses: tuple[License, ...], data_license: License | None, context: LegalSettingsContext | None
) -> tuple[ProblemDetails[LegalSettingsProblem], ...]:
    """Without `enabled_media_licenses`, the server enables its recommended licenses, thus it decides."""
    if data_license is None or not enabled_media_licenses or data_license in enabled_media_licenses:
        return ()
    return (ProblemDetails(detail=DataLicenseNotEnabled(data_license=data_license), context=context),)
