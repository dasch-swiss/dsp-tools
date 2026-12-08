from unittest.mock import Mock

from dsp_vre._create._rdf import KNORA_API_HAS_STILL_IMAGE_FILE_VALUE
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.parsed_project import GlobalLimitedViewPermission
from dsp_vre._create.models.parsed_project import LimitedViewClasses
from dsp_vre._create.models.parsed_project import ParsedPermissions
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.server.default_permissions import create_overrules
from test.unittests._create.constants import ONTO
from test.unittests._create.constants import PROJECT_IRI


def _permissions(
    private: list[str] | None, limited_view: LimitedViewClasses | GlobalLimitedViewPermission
) -> ParsedPermissions:
    return ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC, overrule_private=private, overrule_limited_view=limited_view
    )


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
            default_permissions=DefaultPermissions.PUBLIC,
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
