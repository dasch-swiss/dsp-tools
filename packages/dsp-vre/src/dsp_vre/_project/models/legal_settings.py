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
    """The licenses that the server supports."""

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
    """The legal settings of a project. A project admin sets them."""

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
        """The context of the problems has the shortcode of `parent`. Without `parent`, it is `None`."""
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
