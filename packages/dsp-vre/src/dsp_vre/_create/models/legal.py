"""What `set_legal_settings()` writes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._models.results import SkippedItem

if TYPE_CHECKING:
    from dsp_vre._project.models.legal_settings import License


@dataclass(frozen=True, kw_only=True)
class LegalWrites:
    """
    What `set_legal_settings()` writes.
    `resource_info` is the complete resource-side legal info to send: the values on the server and the new values.
    `None`: no new value.
    `copyright_holder` is a new data copyright holder. The server must allow it before `resource_info` names it.
    """

    licenses_to_enable: tuple[License, ...]
    resource_info: dict[str, Any] | None
    copyright_holder: str | None
    skipped: tuple[SkippedItem, ...]
