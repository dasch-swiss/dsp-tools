"""The rights of the current user (ADR principle 10)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.results import Failure
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.rights import Operation


def allowed_operations(session: Session, *, shortcode: str) -> frozenset[Operation] | Failure:
    """Return the operations that the current user can do in the project."""
    raise NotImplementedError
