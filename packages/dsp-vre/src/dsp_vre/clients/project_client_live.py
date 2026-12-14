from dataclasses import dataclass
from http import HTTPStatus
from typing import Any
from typing import cast

import requests
from requests import RequestException

from dsp_vre.clients.authentication_client import AuthenticationClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.project_client import ProjectClient
from dsp_vre.clients.request_utils import RequestParameters
from dsp_vre.clients.request_utils import ResponseCodeAndText
from dsp_vre.clients.request_utils import log_and_raise_request_exception
from dsp_vre.clients.request_utils import log_request
from dsp_vre.clients.request_utils import log_response

TIMEOUT_30 = 30


@dataclass
class ProjectClientLive(ProjectClient):
    server: str
    auth: AuthenticationClient

    def get_project_iri(self, shortcode: str) -> str:
        url = f"{self.server}/admin/projects/shortcode/{shortcode}"
        params = RequestParameters("GET", url, TIMEOUT_30)
        log_request(params)
        try:
            response = requests.get(params.url, timeout=params.timeout)
        except RequestException as err:
            log_and_raise_request_exception(err)

        log_response(response, status_code=response.status_code)
        if response.ok:
            result = response.json()
            return cast(str, result["project"]["id"])
        if response.status_code == HTTPStatus.NOT_FOUND:
            raise ProjectNotFoundError(f"The project with the shortcode {shortcode} does not exist on this server. ")
        raise FatalNonOkApiResponseCodeError(url, response.status_code, response.text)

    def get_project_shortname(self, shortcode: str) -> str:
        url = f"{self.server}/admin/projects/shortcode/{shortcode}"
        params = RequestParameters("GET", url, TIMEOUT_30)
        log_request(params)
        try:
            response = requests.get(params.url, timeout=params.timeout)
        except RequestException as err:
            log_and_raise_request_exception(err)

        log_response(response, status_code=response.status_code)
        if response.ok:
            result = response.json()
            return cast(str, result["project"]["shortname"])
        if response.status_code == HTTPStatus.NOT_FOUND:
            raise ProjectNotFoundError(f"The project with the shortcode {shortcode} does not exist on this server. ")
        raise FatalNonOkApiResponseCodeError(url, response.status_code, response.text)

    def get_default_data_authorship(self, shortcode: str) -> list[str]:
        url = f"{self.server}/admin/projects/shortcode/{shortcode}"
        params = RequestParameters("GET", url, TIMEOUT_30)
        log_request(params)
        try:
            response = requests.get(params.url, timeout=params.timeout)
        except RequestException as err:
            log_and_raise_request_exception(err)

        log_response(response, status_code=response.status_code)
        if response.ok:
            result = response.json()
            return cast(list[str], result["project"].get("defaultDataAuthorship", []))
        if response.status_code == HTTPStatus.NOT_FOUND:
            raise ProjectNotFoundError(f"The project with the shortcode {shortcode} does not exist on this server. ")
        raise FatalNonOkApiResponseCodeError(url, response.status_code, response.text)

    def post_new_project(self, project_info: dict[str, Any]) -> str | ResponseCodeAndText:
        url = f"{self.server}/admin/projects"
        headers = {"Authorization": f"Bearer {self.auth.get_token()}"}
        params = RequestParameters("POST", url, TIMEOUT_30, headers=headers, data=project_info)
        log_request(params)
        try:
            response = requests.post(
                params.url, timeout=params.timeout, headers=params.headers, data=params.data_serialized
            )
        except RequestException as err:
            log_and_raise_request_exception(err)

        log_response(response, status_code=response.status_code)
        if response.ok:
            result = response.json()
            return cast(str, result["project"]["id"])
        if response.status_code == HTTPStatus.FORBIDDEN:
            raise BadCredentialsError(
                "Only a SystemAdmin can create a project, your permissions are insufficient for this action. "
                "Please contact support@dasch.swiss if you require a new project."
            )
        return ResponseCodeAndText(response.status_code, response.text)

    def set_restricted_view(self, shortcode: str, payload: dict[str, Any]) -> None:
        url = f"{self.server}/admin/projects/shortcode/{shortcode}/RestrictedViewSettings"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.auth.get_token()}"}
        params = RequestParameters("POST", url, TIMEOUT_30, headers=headers, data=payload)
        log_request(params)
        try:
            response = requests.post(
                params.url, timeout=params.timeout, headers=params.headers, data=params.data_serialized
            )
        except RequestException as err:
            log_and_raise_request_exception(err)
        log_response(response, status_code=response.status_code)
        if response.ok:
            return
        if response.status_code == HTTPStatus.FORBIDDEN:
            raise BadCredentialsError(
                "Only a SystemAdmin or ProjectAdmin can set the restricted view, "
                "your permissions are insufficient for this action."
            )
        raise FatalNonOkApiResponseCodeError(url, response.status_code, response.text)
