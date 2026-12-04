"""Log in to a DSP server."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.results import Failure
    from dsp_vre.models.session import Connected


def connect(*, server: str, email: str, password: str) -> Connected | Failure:
    """Log in. Bad credentials or an unreachable server return a `Failure`."""
    raise NotImplementedError
