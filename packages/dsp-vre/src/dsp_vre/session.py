"""The session with a DSP server."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.results import Failure


@dataclass(frozen=True, kw_only=True)
class Session:
    """A logged-in session. Every operation needs one."""

    server: str


@dataclass(frozen=True, kw_only=True)
class Connected:
    session: Session


def connect(*, server: str, email: str, password: str) -> Connected | Failure:
    """Log in. Bad credentials or an unreachable server return a `Failure`."""
    raise NotImplementedError
