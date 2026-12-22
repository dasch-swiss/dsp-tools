"""The login of a session."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field

from dsp_vre.clients.authentication_client import AuthenticationClient


@dataclass(kw_only=True)
class Login(AuthenticationClient):
    """
    The credentials and the token that the server gave for them. It is also the authentication client of `clients/`.
    The token is always there, because `connect` logs in first. Only `_core/http.py` replaces it, after a 401.
    """

    server: str
    email: str
    password: str = field(repr=False)
    token: str = field(repr=False)

    def get_token(self) -> str:
        return self.token
