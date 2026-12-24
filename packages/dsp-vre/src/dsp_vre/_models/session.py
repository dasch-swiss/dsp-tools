"""The session with a DSP server."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._core.models.login import Login


@dataclass(frozen=True, kw_only=True)
class Session:
    """
    A logged-in session. Every operation needs one. [`connect()`][dsp_vre.vre_session.connect] builds it.

    Attributes:
        server: The URL that [`connect`][dsp_vre.vre_session.connect] got.
        authentication: The login of the session. Only the operations use it.
    """

    server: str
    authentication: Login = field(repr=False, compare=False)
