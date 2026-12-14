from unittest.mock import Mock

import pytest

from dsp_vre._constants import KNORA_API_HAS_STILL_IMAGE_FILE_VALUE
from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import PROJECT_MEMBER
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.parsed_project import GlobalLimitedViewPermission
from dsp_vre._create.models.parsed_project import LimitedViewClasses
from dsp_vre._create.models.parsed_project import ParsedPermissions
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.server.default_permissions import create_overrules
from dsp_vre._create.server.default_permissions import read_group_doaps
from dsp_vre._create.server.default_permissions import replace_group_doaps
from dsp_vre.clients.request_utils import ResponseCodeAndText
from test.unittests._create.constants import ONTO
from test.unittests._create.constants import PROJECT_IRI


def _permissions(
    private: list[str] | None, limited_view: LimitedViewClasses | GlobalLimitedViewPermission
) -> ParsedPermissions:
    return ParsedPermissions(overrule_private=private, overrule_limited_view=limited_view)


def _client() -> Mock:
    client = Mock(project_iri=PROJECT_IRI)
    client.create_new_doap.return_value = True
    return client


class TestCreateOverrules:
    def test_without_overrules_sends_nothing(self) -> None:
        client = _client()
        assert create_overrules(client, _permissions(None, GlobalLimitedViewPermission.NONE), CreatedIriCollection())
        client.create_new_doap.assert_not_called()
        client.delete_doap.assert_not_called()

    def test_creates_only_the_overrules(self) -> None:
        client = _client()
        created = CreatedIriCollection(created_classes={str(ONTO.Diary), str(ONTO.Photo)})
        limited = LimitedViewClasses(still_image={str(ONTO.Photo)}, moving_image=set(), audio=set())
        assert create_overrules(client, _permissions([str(ONTO.Diary)], limited), created)
        assert client.create_new_doap.call_count == 2
        client.get_project_doaps.assert_not_called()
        client.delete_doap.assert_not_called()

    def test_reports_a_rejected_overrule(self) -> None:
        client = _client()
        client.create_new_doap.return_value = False
        created = CreatedIriCollection(created_classes={str(ONTO.Diary)})
        assert not create_overrules(client, _permissions([str(ONTO.Diary)], GlobalLimitedViewPermission.NONE), created)


class TestPrivateClassWithAFile:
    def test_creates_a_doap_for_the_class_and_for_its_file_value(self) -> None:
        client = _client()
        created = CreatedIriCollection(created_classes={str(ONTO.Photo)})
        permissions = ParsedPermissions(
            overrule_private=[str(ONTO.Photo)],
            overrule_limited_view=GlobalLimitedViewPermission.NONE,
            private_file_values={str(ONTO.Photo): KNORA_API_HAS_STILL_IMAGE_FILE_VALUE},
        )
        assert create_overrules(client, permissions, created)
        payloads = [c.args[0] for c in client.create_new_doap.call_args_list]
        assert [(p["forResourceClass"], p["forProperty"]) for p in payloads] == [
            (str(ONTO.Photo), None),
            (str(ONTO.Photo), KNORA_API_HAS_STILL_IMAGE_FILE_VALUE),
        ]


class TestReadGroupDoaps:
    def test_returns_only_the_doaps_of_project_admin_and_project_member(self) -> None:
        client = _client()
        client.get_project_doaps.return_value = [
            {"iri": "admin", "forGroup": PROJECT_ADMIN},
            {"iri": "member", "forGroup": PROJECT_MEMBER},
            {"iri": "custom", "forGroup": "http://rdfh.ch/groups/0854/editors"},
            {"iri": "overrule", "forGroup": None, "forResourceClass": str(ONTO.Diary)},
        ]
        assert read_group_doaps(client) == ["admin", "member"]

    def test_retries_a_server_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # in CI, this variable suppresses the retrying mechanism
        monkeypatch.setattr("dsp_vre._create.server.default_permissions.time.sleep", Mock())
        client = _client()
        member = {"iri": "member", "forGroup": PROJECT_MEMBER}
        client.get_project_doaps.side_effect = [ResponseCodeAndText(503, "down"), [member]]
        assert read_group_doaps(client) == ["member"]

    def test_a_refused_read_is_none(self) -> None:
        client = _client()
        client.get_project_doaps.return_value = ResponseCodeAndText(400, "no")
        assert read_group_doaps(client) is None


class TestReplaceGroupDoaps:
    def test_deletes_the_doaps_and_writes_the_new_one(self) -> None:
        client = _client()
        client.delete_doap.return_value = True
        assert replace_group_doaps(client, ["admin", "member"], DefaultPermissions.PRIVATE)
        assert [x.args[0] for x in client.delete_doap.call_args_list] == ["admin", "member"]
        payload = client.create_new_doap.call_args.args[0]
        assert payload["forGroup"].endswith("ProjectMember")
        assert len(payload["hasPermissions"]) == 2

    def test_a_public_doap_lets_everybody_view(self) -> None:
        client = _client()
        assert replace_group_doaps(client, [], DefaultPermissions.PUBLIC)
        assert len(client.create_new_doap.call_args.args[0]["hasPermissions"]) == 4

    def test_a_refused_delete_writes_nothing(self) -> None:
        client = _client()
        client.delete_doap.return_value = ResponseCodeAndText(400, "no")
        assert not replace_group_doaps(client, ["member"], DefaultPermissions.PUBLIC)
        client.create_new_doap.assert_not_called()
