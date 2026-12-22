from typing import Any
from unittest.mock import Mock

import pytest

from dsp_vre import vre_project
from dsp_vre._create import existing
from dsp_vre._project import operations
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.vre_project import License
from dsp_vre.vre_results import ItemDone
from dsp_vre.vre_results import LegalSetting
from dsp_vre.vre_results import LegalSettingsContext
from dsp_vre.vre_results import PartialSuccess
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProgressEvent
from dsp_vre.vre_results import ProgressStep
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import ProjectNotFound
from dsp_vre.vre_results import SkippedItem
from dsp_vre.vre_results import StepStarted
from dsp_vre.vre_results import SummaryFailure
from dsp_vre.vre_results import SummarySuccess
from dsp_vre.vre_session import Session

SESSION = Session(server="http://localhost:3333", authentication=Mock())
CC_BY = "http://rdfh.ch/licenses/cc-by-4.0"
EMPTY_ON_SERVER: dict[str, Any] = {"dataLicense": None, "dataCopyrightHolder": None, "defaultDataAuthorship": []}


def _context(setting: LegalSetting, media_license: License | None = None) -> LegalSettingsContext:
    return LegalSettingsContext(shortcode="0854", setting=setting, media_license=media_license)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(
        get_resource_side_legal_info=Mock(return_value=EMPTY_ON_SERVER),
        get_licenses_of_a_project=Mock(return_value=[]),
    )
    monkeypatch.setattr(operations, "LegalInfoClientLive", Mock(return_value=mock))
    monkeypatch.setattr(existing, "ProjectClientLive", Mock())
    return mock


def test_set_legal_settings_writes_all_fields(client: Mock) -> None:
    settings = vre_project.legal_settings(
        enabled_media_licenses=[License.CC_BY_4_0],
        data_license=License.CC_BY_4_0,
        data_copyright_holder="DaSCH",
        default_data_authorship=["A"],
    )
    assert operations.set_legal_settings(SESSION, shortcode="0854", settings=settings) == SummarySuccess()
    client.enable_license.assert_called_once_with(CC_BY)
    client.post_copyright_holders.assert_called_once_with(["DaSCH"])
    client.set_resource_side_legal_info.assert_called_once_with(
        {"dataLicense": CC_BY, "dataCopyrightHolder": "DaSCH", "defaultDataAuthorship": ["A"]}
    )


def test_a_field_on_the_server_is_skipped_and_kept(client: Mock) -> None:
    on_server: dict[str, Any] = {
        "dataLicense": "http://other",
        "dataCopyrightHolder": None,
        "defaultDataAuthorship": [],
    }
    client.get_resource_side_legal_info.return_value = on_server
    settings = vre_project.legal_settings(data_license=License.CC_BY_4_0, data_copyright_holder="DaSCH")
    result = operations.set_legal_settings(SESSION, shortcode="0854", settings=settings)
    assert result == SummarySuccess(skipped=(SkippedItem(context=_context(LegalSetting.DATA_LICENSE)),))
    client.set_resource_side_legal_info.assert_called_once_with(
        {"dataLicense": "http://other", "dataCopyrightHolder": "DaSCH", "defaultDataAuthorship": []}
    )


def test_a_copyright_holder_on_the_server_is_not_added_again(client: Mock) -> None:
    on_server: dict[str, Any] = {"dataLicense": None, "dataCopyrightHolder": "Other", "defaultDataAuthorship": []}
    client.get_resource_side_legal_info.return_value = on_server
    settings = vre_project.legal_settings(data_copyright_holder="DaSCH", default_data_authorship=["A"])
    operations.set_legal_settings(SESSION, shortcode="0854", settings=settings)
    client.post_copyright_holders.assert_not_called()
    client.set_resource_side_legal_info.assert_called_once_with(on_server | {"defaultDataAuthorship": ["A"]})


def test_all_fields_on_the_server_write_nothing(client: Mock) -> None:
    on_server: dict[str, Any] = {
        "dataLicense": "http://other",
        "dataCopyrightHolder": "Other",
        "defaultDataAuthorship": ["B"],
    }
    client.get_resource_side_legal_info.return_value = on_server
    settings = vre_project.legal_settings(
        data_license=License.CC_BY_4_0, data_copyright_holder="DaSCH", default_data_authorship=["A"]
    )
    result = operations.set_legal_settings(SESSION, shortcode="0854", settings=settings)
    assert result == SummarySuccess(
        skipped=(
            SkippedItem(context=_context(LegalSetting.DATA_LICENSE)),
            SkippedItem(context=_context(LegalSetting.DATA_COPYRIGHT_HOLDER)),
            SkippedItem(context=_context(LegalSetting.DEFAULT_DATA_AUTHORSHIP)),
        )
    )
    client.post_copyright_holders.assert_not_called()
    client.set_resource_side_legal_info.assert_not_called()


def test_an_enabled_license_is_skipped(client: Mock) -> None:
    client.get_licenses_of_a_project.return_value = [{"id": CC_BY}]
    settings = vre_project.legal_settings(enabled_media_licenses=[License.CC_BY_4_0, License.BORIS])
    result = operations.set_legal_settings(SESSION, shortcode="0854", settings=settings)
    assert result == SummarySuccess(
        skipped=(SkippedItem(context=_context(LegalSetting.ENABLED_MEDIA_LICENSE, License.CC_BY_4_0)),)
    )
    client.enable_license.assert_called_once_with("http://rdfh.ch/licenses/boris")


def test_a_project_that_does_not_exist_is_a_failure(monkeypatch: pytest.MonkeyPatch, client: Mock) -> None:
    project_client = Mock(get_project_iri=Mock(side_effect=ProjectNotFoundError("no")))
    monkeypatch.setattr(existing, "ProjectClientLive", Mock(return_value=project_client))
    result = operations.set_legal_settings(
        SESSION, shortcode="0854", settings=vre_project.legal_settings(data_copyright_holder="D")
    )
    assert result == SummaryFailure(
        problems=(ProblemDetails(detail=ProjectNotFound(), context=ProjectContext(shortcode="0854")),)
    )
    client.set_resource_side_legal_info.assert_not_called()


def test_invalid_settings_write_nothing(client: Mock) -> None:
    result = operations.set_legal_settings(
        SESSION, shortcode="0854", settings=vre_project.legal_settings(data_copyright_holder="")
    )
    assert isinstance(result, SummaryFailure)
    client.get_resource_side_legal_info.assert_not_called()


def test_a_server_error_before_the_writes_is_a_failure(client: Mock) -> None:
    client.get_resource_side_legal_info.side_effect = DspApiRequestError("down")
    result = operations.set_legal_settings(
        SESSION, shortcode="0854", settings=vre_project.legal_settings(data_copyright_holder="D")
    )
    assert isinstance(result, SummaryFailure)


def test_a_server_error_during_the_writes_is_a_partial_success(client: Mock) -> None:
    client.set_resource_side_legal_info.side_effect = DspApiRequestError("down")
    result = operations.set_legal_settings(
        SESSION, shortcode="0854", settings=vre_project.legal_settings(data_copyright_holder="D")
    )
    assert isinstance(result, PartialSuccess)


@pytest.mark.usefixtures("client")
def test_one_item_for_each_license_and_each_field() -> None:
    events: list[ProgressEvent] = []
    settings = vre_project.legal_settings(enabled_media_licenses=[License.CC_BY_4_0], data_copyright_holder="D")
    operations.set_legal_settings(SESSION, shortcode="0854", settings=settings, on_progress=events.append)
    assert events[0] == StepStarted(step=ProgressStep.LEGAL_SETTINGS, total=2)
    assert ItemDone(step=ProgressStep.LEGAL_SETTINGS, done=2, total=2) in events
