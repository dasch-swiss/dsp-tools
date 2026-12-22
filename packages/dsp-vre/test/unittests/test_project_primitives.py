import pytest
import requests_mock

from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.login import Login
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.session import Session
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre._project.primitives import read_project

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
URL = f"{SERVER}/admin/projects/shortcode/0854"


def test_read_project_gives_the_handle(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.get(URL, json={"project": {"id": "project-iri"}})
    assert read_project(SESSION, "0854") == Success(ProjectHandle(server=SERVER, shortcode="0854", iri="project-iri"))


@pytest.mark.parametrize("status", [400, 404])
def test_a_project_that_does_not_exist(requests_mock: requests_mock.Mocker, status: int) -> None:
    requests_mock.get(URL, status_code=status)
    assert read_project(SESSION, "0854") == Failure(NotFound(context=ProjectContext(shortcode="0854")))


def test_an_unexpected_status_is_a_defect(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.get(URL, status_code=403)
    with pytest.raises(UnexpectedStatusError):
        read_project(SESSION, "0854")


def test_an_answer_without_the_iri_is_a_defect(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.get(URL, json={"project": {}})
    with pytest.raises(MalformedAnswerError, match=r"project\.id"):
        read_project(SESSION, "0854")
