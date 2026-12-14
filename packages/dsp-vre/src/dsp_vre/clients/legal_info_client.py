from typing import Any
from typing import Protocol

from dsp_vre.clients.authentication_client import AuthenticationClient


class LegalInfoClient(Protocol):
    """
    Protocol class/interface for the legal info endpoint of the admin API.
    """

    server: str
    project_shortcode: str
    auth: AuthenticationClient

    def post_copyright_holders(self, copyright_holders: list[str]) -> None:
        """Send a list of new copyright holders to the API"""

    def get_licenses_of_a_project(self, enabled_only: bool) -> list[dict[str, Any]]:
        """Get a list of enabled licenses for the project."""

    def set_resource_side_legal_info(self, legal_info: dict[str, Any]) -> None:
        """Set the project-wide resource-side legal info (data license, copyright holder, authorship)."""

    def enable_license(self, license_iri: str) -> None:
        """Enable a license for the project."""

    def get_resource_side_legal_info(self) -> dict[str, Any]:
        """The data license, the data copyright holder and the default data authorship of the project."""
