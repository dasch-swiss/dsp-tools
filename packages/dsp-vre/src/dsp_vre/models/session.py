"""The session with a DSP server."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.clients.authentication_client import AuthenticationClient


@dataclass(frozen=True, kw_only=True)
class Session:
    """A logged-in session. Every operation needs one. `connect()` builds it."""

    server: str
    authentication: AuthenticationClient = field(repr=False, compare=False)


@dataclass(frozen=True, kw_only=True)
class Connected:
    session: Session
