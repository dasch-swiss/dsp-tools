from __future__ import annotations

from unittest.mock import Mock

import pytest
import requests_mock

from dsp_vre._core.models.answer import Answer
from dsp_vre._core.models.errors import UnexpectedStatusError
from dsp_vre._core.models.login import Login
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Failure
from dsp_vre._core.refusals import explaining_read
from dsp_vre._core.refusals import project_path
from dsp_vre._core.refusals import refused_create
from dsp_vre._core.refusals import refused_in_project
from dsp_vre._core.refusals import refused_write
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.session import Session

SERVER = "http://localhost:3333"
SESSION = Session(server=SERVER, authentication=Login(server=SERVER, email="e", password="p", token="t"))
PROJECT_URL = f"{SERVER}/admin/projects/shortcode/0854"
ITEM = GroupContext(group="editors")
FORBIDDEN = Answer(status=403, body="")
INVALID = Answer(status=400, body='{"message": "Too long."}')
MISSING_RIGHT = MissingRight(context=ITEM, needs=RequiredRole.PROJECT_ADMIN)
REJECTED = Rejected(context=ITEM, reason="Too long.")


@pytest.mark.parametrize(("answer", "problem"), [(FORBIDDEN, MISSING_RIGHT), (INVALID, REJECTED)])
class TestRefusals:
    def test_the_status_counts_if_no_read_explains_it(self, answer: Answer, problem: MissingRight | Rejected) -> None:
        result = refused_create(answer, ITEM, lambda: None, needs=RequiredRole.PROJECT_ADMIN)
        assert result == Failure(problem)

    def test_an_item_that_exists_is_more_precise(self, answer: Answer, problem: MissingRight | Rejected) -> None:  # noqa: ARG002
        assert refused_create(answer, ITEM, lambda: "iri") == Failure(AlreadyExists(context=ITEM, iri="iri"))

    @pytest.mark.parametrize("status", [400, 404])
    def test_a_missing_project_is_more_precise(
        self,
        requests_mock: requests_mock.Mocker,
        answer: Answer,
        problem: MissingRight | Rejected,  # noqa: ARG002
        status: int,
    ) -> None:
        requests_mock.get(PROJECT_URL, status_code=status)
        result = refused_in_project(SESSION, "0854", answer, ITEM)
        assert result == Failure(NotFound(context=ProjectContext(shortcode="0854")))

    @pytest.mark.parametrize("status", [200, 403])
    def test_a_project_that_is_there_or_that_the_user_cannot_read_explains_nothing(
        self, requests_mock: requests_mock.Mocker, answer: Answer, problem: MissingRight | Rejected, status: int
    ) -> None:
        requests_mock.get(PROJECT_URL, status_code=status)
        result = refused_in_project(SESSION, "0854", answer, ITEM, needs=RequiredRole.PROJECT_ADMIN)
        assert result == Failure(problem)


def test_a_primitive_can_name_the_status_codes_of_a_rejection() -> None:
    answer = Answer(status=409, body="Too long.")
    assert refused_write(answer, ITEM, lambda: None, rejections=(400, 409)) == Failure(REJECTED)


def test_a_status_that_no_primitive_expects_is_a_defect() -> None:
    find_reason = Mock()
    with pytest.raises(UnexpectedStatusError, match="409"):
        refused_write(Answer(status=409, body=""), ITEM, find_reason)
    find_reason.assert_not_called()


def test_a_read_after_a_refusal_with_an_unexpected_status_is_a_defect(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.get(PROJECT_URL, status_code=409)
    with pytest.raises(UnexpectedStatusError):
        explaining_read(SESSION, "/admin/projects/shortcode/0854")


def test_a_404_in_a_missing_project(requests_mock: requests_mock.Mocker) -> None:
    requests_mock.get(PROJECT_URL, status_code=404)
    result = refused_in_project(SESSION, "0854", Answer(status=404, body=""), ITEM)
    assert result == Failure(NotFound(context=ProjectContext(shortcode="0854")))


def test_the_shortcode_is_quoted_in_the_route() -> None:
    assert project_path("08/54") == "/admin/projects/shortcode/08%2F54"
