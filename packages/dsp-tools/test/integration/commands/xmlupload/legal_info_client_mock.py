from dataclasses import dataclass
from dataclasses import field
from typing import Any

from dsp_vre.clients import AuthenticationClient
from dsp_vre.clients import LegalInfoClient
from test.integration.commands.xmlupload.authentication_client_mock import AuthenticationClientMockBase


@dataclass
class LegalInfoClientMockBase(LegalInfoClient):
    server: str = "http://localhost:3333"
    project_shortcode: str = "9999"
    auth: AuthenticationClient = field(default_factory=AuthenticationClientMockBase)

    def post_copyright_holders(self, copyright_holders: list[str]) -> None:
        pass

    def get_licenses_of_a_project(self, enabled_only: bool) -> list[dict[str, Any]]:  # noqa: ARG002
        return []

    def set_resource_side_legal_info(self, legal_info: dict[str, Any]) -> None:
        pass

    def enable_unknown_license(self) -> None:
        pass

    def enable_license(self, license_iri: str) -> None:
        pass

    def get_resource_side_legal_info(self) -> dict[str, Any]:
        return {}
