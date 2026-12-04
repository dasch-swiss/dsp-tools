from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import LegalSettingsContext
    from dsp_vre.models.contexts import ProjectContext
    from dsp_vre.models.problems import ProblemDetails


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

    enabled_licenses: tuple[License, ...] = ()
    data_license: License | None = None
    data_copyright_holder: str | None = None
    default_data_authorship: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> LegalSettingsContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: ProjectContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError
