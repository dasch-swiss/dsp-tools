"""The session with a DSP server."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.clients.authentication_client import AuthenticationClient


@dataclass(frozen=True, kw_only=True)
class Session:
    """
    A logged-in session. Every operation needs one. [`connect()`][dsp_vre.vre_session.connect] builds it.

    Attributes:
        server: The URL that [`connect`][dsp_vre.vre_session.connect] got.
        authentication: The login of the session. Only the operations use it.
    """

    server: str
    authentication: AuthenticationClient = field(repr=False, compare=False)


@dataclass(frozen=True, kw_only=True)
class Connected:
    """
    The result of a successful login. [`connect`][dsp_vre.vre_session.connect] returns it or a
    [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure].

    Attributes:
        session: The session for each operation.
    """

    session: Session
