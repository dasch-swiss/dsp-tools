from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

import pytest
import requests

from dsp_vre._core.models.errors import ConnectionLostError
from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.login import Login
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._models.contexts import LegalSetting
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.session import Session
from dsp_vre._project import primitives
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre._project.models.legal_settings_on_server import DataLegalSettings
from dsp_vre._project.models.legal_settings_on_server import LegalSettingsOnServer
from dsp_vre.vre_project import License
from dsp_vre.vre_project import project
from dsp_vre.vre_texts import description

if TYPE_CHECKING:
    from collections.abc import Callable

    from requests_mock import Mocker

    from dsp_vre._core.models.results import Result
    from dsp_vre._project.models.problems import ProjectProblem

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
PROJECTS_URL = f"{SERVER}/admin/projects"
URL = f"{PROJECTS_URL}/shortcode/0854"
LEGAL_URL = f"{URL}/legal-info"
CONTEXT = ProjectContext(shortcode="0854")
PROJECT = project(
    shortcode="0854", shortname="daschland", longname="Daschland", description=description(en="A"), keywords=["art"]
)
ON_SERVER = {"project": {"id": "project-iri", "enabledLicenses": []}}


class TestReads:
    def test_read_project_gives_the_handle(self, requests_mock: Mocker) -> None:
        requests_mock.get(URL, json=ON_SERVER)
        handle = ProjectHandle(server=SERVER, shortcode="0854", iri="project-iri")
        assert primitives.read_project(SESSION, "0854") == Success(handle)

    def test_read_legal_settings(self, requests_mock: Mocker) -> None:
        fields = {
            "enabledLicenses": ["license-1", "license-2"],
            "dataLicense": "license-3",
            "dataCopyrightHolder": "DaSCH",
            "defaultDataAuthorship": ["Ada", "Bob"],
        }
        requests_mock.get(URL, json={"project": fields})
        assert primitives.read_legal_settings(SESSION, "0854") == Success(
            LegalSettingsOnServer(
                enabled_license_iris=("license-1", "license-2"),
                data=DataLegalSettings(
                    license_iri="license-3", copyright_holder="DaSCH", default_authorship=("Ada", "Bob")
                ),
            )
        )

    def test_the_settings_of_the_data_can_be_missing(self, requests_mock: Mocker) -> None:
        requests_mock.get(URL, json=ON_SERVER)
        assert primitives.read_legal_settings(SESSION, "0854") == Success(LegalSettingsOnServer())

    @pytest.mark.parametrize("read", [primitives.read_project, primitives.read_legal_settings])
    @pytest.mark.parametrize("status", [400, 404])
    def test_a_project_that_does_not_exist(
        self, requests_mock: Mocker, read: Callable[[Session, str], object], status: int
    ) -> None:
        requests_mock.get(URL, status_code=status)
        assert read(SESSION, "0854") == Failure(NotFound(context=CONTEXT))

    @pytest.mark.parametrize("read", [primitives.read_project, primitives.read_legal_settings])
    def test_an_unexpected_status_is_a_defect(
        self, requests_mock: Mocker, read: Callable[[Session, str], object]
    ) -> None:
        requests_mock.get(URL, status_code=403)
        with pytest.raises(UnexpectedStatusError):
            read(SESSION, "0854")

    @pytest.mark.parametrize("read", [primitives.read_project, primitives.read_legal_settings])
    def test_an_answer_without_the_fields_is_a_defect(
        self, requests_mock: Mocker, read: Callable[[Session, str], object]
    ) -> None:
        requests_mock.get(URL, json={"project": {}})
        with pytest.raises(MalformedAnswerError, match=r"project\.(id|enabledLicenses)"):
            read(SESSION, "0854")


class TestCreateProject:
    def test_the_project_is_created_with_one_request(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, json=ON_SERVER)
        result = primitives.create_project(SESSION, PROJECT, enabled_media_licenses=(License.BORIS,))
        assert result == Success(Created(context=CONTEXT, iri="project-iri"))
        assert [x.json() for x in requests_mock.request_history] == [
            {
                "shortcode": "0854",
                "shortname": "daschland",
                "longname": "Daschland",
                "description": [{"value": "A", "language": "en"}],
                "keywords": ["art"],
                "status": True,
                "selfjoin": False,
                "enabledLicenses": ["http://rdfh.ch/licenses/boris"],
            }
        ]

    def test_an_unexpected_status_of_the_read_after_a_refusal_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, status_code=400)
        requests_mock.get(URL, status_code=409)
        with pytest.raises(UnexpectedStatusError):
            primitives.create_project(SESSION, PROJECT)

    def test_without_licenses_the_server_selects_them(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, json=ON_SERVER)
        primitives.create_project(SESSION, PROJECT)
        assert "enabledLicenses" not in requests_mock.request_history[0].json()

    @pytest.mark.parametrize("status", [400, 403])
    def test_a_project_with_the_shortcode_exists(self, requests_mock: Mocker, status: int) -> None:
        requests_mock.post(PROJECTS_URL, status_code=status)
        requests_mock.get(URL, json=ON_SERVER)
        result = primitives.create_project(SESSION, PROJECT)
        assert result == Failure(AlreadyExists(context=CONTEXT, iri="project-iri"))

    def test_the_user_has_no_right(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, status_code=403)
        requests_mock.get(URL, status_code=404)
        result = primitives.create_project(SESSION, PROJECT)
        assert result == Failure(MissingRight(context=CONTEXT, needs=RequiredRole.SYSTEM_ADMIN))

    def test_the_server_rejects_the_project(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, status_code=400, json={"message": "The shortname exists."})
        requests_mock.get(URL, status_code=404)
        result = primitives.create_project(SESSION, PROJECT)
        assert result == Failure(Rejected(context=CONTEXT, reason="The shortname exists."))

    def test_an_answer_without_the_iri_is_a_defect(self, requests_mock: Mocker) -> None:
        requests_mock.post(PROJECTS_URL, json={"project": {}})
        with pytest.raises(MalformedAnswerError, match=r"project\.id"):
            primitives.create_project(SESSION, PROJECT)


def _enable() -> Result[Written, ProjectProblem]:
    return primitives.enable_media_license(SESSION, "0854", License.CC_BY_4_0)


def _disable() -> Result[Written, ProjectProblem]:
    return primitives.disable_media_license(SESSION, "0854", License.CC_BY_4_0)


def _allow() -> Result[Written, ProjectProblem]:
    return primitives.allow_copyright_holder(SESSION, "0854", "DaSCH")


def _set_data() -> Result[Written, ProjectProblem]:
    settings = DataLegalSettings(license_iri="license-iri", copyright_holder="DaSCH", default_authorship=("Ada", "Bob"))
    return primitives.set_data_legal_settings(SESSION, "0854", settings)


def _legal(setting: LegalSetting, media_license: License | None = None) -> LegalSettingsContext:
    return LegalSettingsContext(shortcode="0854", setting=setting, media_license=media_license)


CC_BY_URL = f"{LEGAL_URL}/licenses/http%3A%2F%2Frdfh.ch%2Flicenses%2Fcc-by-4.0"
DATA_PAYLOAD = {
    "dataLicense": "license-iri",
    "dataCopyrightHolder": "DaSCH",
    "defaultDataAuthorship": ["Ada", "Bob"],
}
WRITES = [
    pytest.param(
        _enable, "PUT", f"{CC_BY_URL}/enable", None, _legal(LegalSetting.ENABLED_MEDIA_LICENSE, License.CC_BY_4_0),
        id="enable"
    ),
    pytest.param(
        _disable, "PUT", f"{CC_BY_URL}/disable", None, _legal(LegalSetting.DISABLED_MEDIA_LICENSE, License.CC_BY_4_0),
        id="disable"
    ),
    pytest.param(
        _allow, "POST", f"{LEGAL_URL}/copyright-holders", {"data": ["DaSCH"]},
        _legal(LegalSetting.ALLOWED_COPYRIGHT_HOLDER), id="allow"
    ),
    pytest.param(
        _set_data, "PUT", f"{LEGAL_URL}/resource", DATA_PAYLOAD, _legal(LegalSetting.DATA_SETTINGS), id="data"
    ),
]  # fmt: skip


@pytest.mark.parametrize(("write", "method", "url", "payload", "context"), WRITES)
class TestWritesOfTheLegalSettings:
    def test_one_request(
        self,
        requests_mock: Mocker,
        write: Callable[[], object],
        method: str,
        url: str,
        payload: dict[str, Any] | None,
        context: LegalSettingsContext,
    ) -> None:
        requests_mock.register_uri(method, url)
        assert write() == Success(Written(context=context))
        sent = [(x.method, x.url, x.json() if x.body else None) for x in requests_mock.request_history]
        assert sent == [(method, url, payload)]

    @pytest.mark.parametrize("status", [400, 403])
    def test_the_project_does_not_exist(
        self,
        requests_mock: Mocker,
        write: Callable[[], object],
        method: str,
        url: str,
        payload: object,  # noqa: ARG002
        context: LegalSettingsContext,  # noqa: ARG002
        status: int,
    ) -> None:
        requests_mock.register_uri(method, url, status_code=status)
        requests_mock.get(URL, status_code=404)
        assert write() == Failure(NotFound(context=CONTEXT))

    def test_the_user_has_no_right(
        self,
        requests_mock: Mocker,
        write: Callable[[], object],
        method: str,
        url: str,
        payload: object,  # noqa: ARG002
        context: LegalSettingsContext,
    ) -> None:
        requests_mock.register_uri(method, url, status_code=403)
        requests_mock.get(URL, json=ON_SERVER)
        assert write() == Failure(MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN))

    def test_the_server_rejects_the_value(
        self,
        requests_mock: Mocker,
        write: Callable[[], object],
        method: str,
        url: str,
        payload: object,  # noqa: ARG002
        context: LegalSettingsContext,
    ) -> None:
        requests_mock.register_uri(method, url, status_code=400, json={"message": "Too long."})
        requests_mock.get(URL, json=ON_SERVER)
        assert write() == Failure(Rejected(context=context, reason="Too long."))

    def test_defects(
        self,
        requests_mock: Mocker,
        write: Callable[[], object],
        method: str,
        url: str,
        payload: object,  # noqa: ARG002
        context: object,  # noqa: ARG002
    ) -> None:
        requests_mock.register_uri(method, url, status_code=500)
        with pytest.raises(ServerError):
            write()
        requests_mock.register_uri(method, url, status_code=409)
        with pytest.raises(UnexpectedStatusError):
            write()
        requests_mock.register_uri(method, url, exc=requests.ConnectTimeout)
        with pytest.raises(ConnectionLostError):
            write()


def test_a_data_setting_without_a_value_is_deleted(requests_mock: Mocker) -> None:
    requests_mock.put(f"{LEGAL_URL}/resource")
    primitives.set_data_legal_settings(SESSION, "0854", DataLegalSettings())
    assert requests_mock.request_history[0].json() == {
        "dataLicense": None,
        "dataCopyrightHolder": None,
        "defaultDataAuthorship": [],
    }
