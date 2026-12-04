"""How to continue an interrupted operation."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.results import ContinuationState
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session


def resume(session: Session, *, state: ContinuationState) -> Result:
    """Continue an interrupted operation."""
    raise NotImplementedError
