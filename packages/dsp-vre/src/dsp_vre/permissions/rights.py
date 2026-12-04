"""The rights of the current user (ADR principle 10)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.permissions.models.rights import Operation
    from dsp_vre.results import Failure
    from dsp_vre.session import Session


def allowed_operations(session: Session, *, shortcode: str) -> frozenset[Operation] | Failure:
    """Return the operations that the current user can do in the project."""
    raise NotImplementedError
