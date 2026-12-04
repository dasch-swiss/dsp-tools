"""The session with a DSP server."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Session:
    """A logged-in session. Every operation needs one."""

    server: str


@dataclass(frozen=True, kw_only=True)
class Connected:
    session: Session
