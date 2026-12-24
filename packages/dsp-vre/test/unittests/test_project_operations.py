from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from typing import assert_type
from unittest.mock import Mock
from unittest.mock import call

import pytest

from dsp_vre._project import primitives as primitives_module
from dsp_vre._project.models.legal_settings_on_server import DataLegalSettings
from dsp_vre._project.models.legal_settings_on_server import LegalSettingsOnServer
from dsp_vre.vre_project import License
from dsp_vre.vre_project import create_or_skip_project
from dsp_vre.vre_project import create_project
from dsp_vre.vre_project import legal_settings
from dsp_vre.vre_project import project
from dsp_vre.vre_project import set_legal_settings
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import DataLicenseNotCreativeCommons
from dsp_vre.vre_results import Entry
from dsp_vre.vre_results import Existing
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import InvalidInput
from dsp_vre.vre_results import InvalidShortcode
from dsp_vre.vre_results import LegalSetting
from dsp_vre.vre_results import LegalSettingsContext
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotAttempted
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import OutcomeUnknown
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnsupportedDataError
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import description

if TYPE_CHECKING:
    from collections.abc import Callable

    from dsp_vre.vre_project import ProjectLegalSettings
    from dsp_vre.vre_results import Context
    from dsp_vre.vre_results import Progress
    from dsp_vre.vre_results import Result

SHORTCODE = "0854"
IRI = "http://rdfh.ch/projects/0854"
CC_BY_IRI = "http://rdfh.ch/licenses/cc-by-4.0"
CC_0_IRI = "http://rdfh.ch/licenses/cc-0-1.0"
BORIS_IRI = "http://rdfh.ch/licenses/boris"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
PROJECT = project(
    shortcode=SHORTCODE, shortname="daschland", longname="Daschland", description=description(en="A"), keywords=["art"]
)
SETTINGS = legal_settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.BORIS],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="DaSCH",
    default_data_authorship=["Ada"],
)
DATA = DataLegalSettings(license_iri=CC_BY_IRI, copyright_holder="DaSCH", default_authorship=("Ada",))
OLD_DATA = DataLegalSettings(license_iri="old-license", copyright_holder="Old", default_authorship=("Old author",))
DEFECT = ConnectionLostError("down")


def _legal(setting: LegalSetting | None = None, media_license: License | None = None) -> LegalSettingsContext:
    return LegalSettingsContext(shortcode=SHORTCODE, setting=setting, media_license=media_license)


CONTEXT = ProjectContext(shortcode=SHORTCODE)
LEGAL = _legal()
CC_BY = _legal(LegalSetting.ENABLED_MEDIA_LICENSE, License.CC_BY_4_0)
BORIS = _legal(LegalSetting.ENABLED_MEDIA_LICENSE, License.BORIS)
NO_CC_0 = _legal(LegalSetting.DISABLED_MEDIA_LICENSE, License.CC_0_1_0)
HOLDER = _legal(LegalSetting.ALLOWED_COPYRIGHT_HOLDER)
DATA_SETTINGS = _legal(LegalSetting.DATA_SETTINGS)
SETTING_STEPS = (CC_BY, BORIS, HOLDER, DATA_SETTINGS)

CREATED = Success(Created(context=CONTEXT, iri=IRI))
EXISTS = Failure(AlreadyExists(context=CONTEXT, iri=IRI))
NOT_FOUND = Failure(NotFound(context=CONTEXT))
REJECTED = Failure(Rejected(context=CONTEXT, reason="no"))


def _project(outcome: Result[Any, Any]) -> dict[Context, Result[Any, Any]]:
    return {CONTEXT: outcome}


def _written(*steps: Context) -> dict[Context, Result[Any, Any]]:
    return {x: Success(Written(context=x)) for x in steps}


def _not_attempted(*steps: Context, blocked_by: Context | None) -> dict[Context, Result[Any, Any]]:
    return {x: Failure(NotAttempted(context=x, blocked_by=blocked_by)) for x in steps}


def _report(outcomes: dict[Context, Result[Any, Any]]) -> Report[Any, Any]:
    """The report with the outcome of each step. The project is its own item, each other step is of the settings."""
    return Report(
        tuple(Entry(step=x, item=x if x == CONTEXT else LEGAL, outcome=outcome) for x, outcome in outcomes.items())
    )


def _stopped(outcomes: dict[Context, Result[Any, Any]]) -> Failure[Stopped[Any, Any]]:
    return Failure(Stopped(context=CONTEXT, report=_report(outcomes), cause=DEFECT))


@pytest.fixture
def primitives(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """The project does not exist, and each write succeeds. `mock_calls` holds the calls in their order."""

    def write_license(setting: LegalSetting) -> Callable[[Session, str, License], Success[Written]]:
        return lambda _session, _shortcode, x: Success(Written(context=_legal(setting, x)))

    mock = Mock()
    mock.create_project.return_value = CREATED
    mock.read_legal_settings.return_value = NOT_FOUND
    mock.enable_media_license.side_effect = write_license(LegalSetting.ENABLED_MEDIA_LICENSE)
    mock.disable_media_license.side_effect = write_license(LegalSetting.DISABLED_MEDIA_LICENSE)
    mock.allow_copyright_holder.return_value = Success(Written(context=HOLDER))
    mock.set_data_legal_settings.return_value = Success(Written(context=DATA_SETTINGS))
    for name in (
        "create_project",
        "read_legal_settings",
        "enable_media_license",
        "disable_media_license",
        "allow_copyright_holder",
        "set_data_legal_settings",
    ):
        monkeypatch.setattr(primitives_module, name, getattr(mock, name))
    return mock


@pytest.fixture
def existing(primitives: Mock) -> Mock:
    """The project exists, with a license that the input does not have, and with other settings of its data."""
    primitives.create_project.return_value = EXISTS
    primitives.read_legal_settings.return_value = Success(
        LegalSettingsOnServer(enabled_license_iris=(CC_0_IRI, BORIS_IRI), data=OLD_DATA)
    )
    return primitives


WRITE_CALLS = [
    call.enable_media_license(SESSION, SHORTCODE, License.CC_BY_4_0),
    call.enable_media_license(SESSION, SHORTCODE, License.BORIS),
    call.allow_copyright_holder(SESSION, SHORTCODE, "DaSCH"),
    call.set_data_legal_settings(SESSION, SHORTCODE, DATA),
]
REPLACE_CALLS = [
    *WRITE_CALLS[:2],
    call.disable_media_license(SESSION, SHORTCODE, License.CC_0_1_0),
    *WRITE_CALLS[2:],
]


class TestSetLegalSettings:
    def test_invalid_input(self, existing: Mock) -> None:
        settings = legal_settings(data_license=License.CC_0_1_0)
        problem = ProblemDetails(detail=DataLicenseNotCreativeCommons(data_license=License.CC_0_1_0), context=LEGAL)
        assert set_legal_settings(SESSION, SHORTCODE, settings) == Failure(
            InvalidInput(context=CONTEXT, problems=(problem,))
        )
        assert existing.mock_calls == []

    def test_the_project_does_not_exist(self, primitives: Mock) -> None:
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == NOT_FOUND
        assert primitives.mock_calls == [call.read_legal_settings(SESSION, SHORTCODE)]

    def test_all_values_of_the_server_are_replaced(self, existing: Mock) -> None:
        result = set_legal_settings(SESSION, SHORTCODE, SETTINGS)
        assert result == Success(_report(_written(CC_BY, BORIS, NO_CC_0, HOLDER, DATA_SETTINGS)))
        assert existing.mock_calls == [call.read_legal_settings(SESSION, SHORTCODE), *REPLACE_CALLS]

    @pytest.mark.parametrize(
        ("settings", "steps", "data"),
        [
            (
                legal_settings(data_license=License.CC_BY_4_0),
                [DATA_SETTINGS],
                replace(OLD_DATA, license_iri=CC_BY_IRI),
            ),
            (
                legal_settings(data_copyright_holder="DaSCH"),
                [HOLDER, DATA_SETTINGS],
                replace(OLD_DATA, copyright_holder="DaSCH"),
            ),
            (
                legal_settings(default_data_authorship=["Ada"]),
                [DATA_SETTINGS],
                replace(OLD_DATA, default_authorship=("Ada",)),
            ),
        ],
    )
    def test_the_server_keeps_the_omitted_settings(
        self, existing: Mock, settings: ProjectLegalSettings, steps: list[Context], data: DataLegalSettings
    ) -> None:
        result = set_legal_settings(SESSION, SHORTCODE, settings)
        assert result == Success(_report(_written(*steps)))
        existing.set_data_legal_settings.assert_called_once_with(SESSION, SHORTCODE, data)
        existing.disable_media_license.assert_not_called()

    def test_only_licenses(self, existing: Mock) -> None:
        settings = legal_settings(enabled_media_licenses=[License.BORIS])
        assert set_legal_settings(SESSION, SHORTCODE, settings) == Success(_report(_written(BORIS, NO_CC_0)))
        existing.set_data_legal_settings.assert_not_called()

    def test_a_license_that_the_input_repeats_is_one_step(self, existing: Mock) -> None:  # noqa: ARG002
        settings = legal_settings(enabled_media_licenses=[License.BORIS, License.BORIS])
        assert set_legal_settings(SESSION, SHORTCODE, settings) == Success(_report(_written(BORIS, NO_CC_0)))

    def test_no_settings(self, existing: Mock) -> None:
        assert set_legal_settings(SESSION, SHORTCODE, legal_settings()) == Success(Report(()))
        assert existing.mock_calls == [call.read_legal_settings(SESSION, SHORTCODE)]

    def test_an_unknown_license_cannot_be_replaced(self, existing: Mock) -> None:
        on_server = LegalSettingsOnServer(enabled_license_iris=(CC_0_IRI, "unknown-iri"), data=OLD_DATA)
        existing.read_legal_settings.return_value = Success(on_server)
        result = set_legal_settings(SESSION, SHORTCODE, SETTINGS)
        assert isinstance(result, Failure)
        assert isinstance(result.problem, Stopped)
        assert isinstance(result.problem.cause, UnsupportedDataError)
        assert "unknown-iri" in str(result.problem.cause)
        assert result.problem.report == Report(())
        assert existing.mock_calls == [call.read_legal_settings(SESSION, SHORTCODE)]
        without_licenses = replace(SETTINGS, enabled_media_licenses=())
        expected = _report(_written(HOLDER, DATA_SETTINGS))
        assert set_legal_settings(SESSION, SHORTCODE, without_licenses) == Success(expected)

    def test_a_failed_copyright_holder_blocks_only_the_data_settings(self, existing: Mock) -> None:
        refused = Failure(Rejected(context=HOLDER, reason="no"))
        existing.allow_copyright_holder.return_value = refused
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == Success(
            _report(
                _written(CC_BY, BORIS, NO_CC_0) | {HOLDER: refused} | _not_attempted(DATA_SETTINGS, blocked_by=HOLDER)
            )
        )

    def test_a_failed_data_license_blocks_the_data_settings_and_the_disabling(self, existing: Mock) -> None:
        refused = Failure(MissingRight(context=CC_BY))
        existing.enable_media_license.side_effect = [refused, Success(Written(context=BORIS))]
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == Success(
            _report(
                {CC_BY: refused}
                | _written(BORIS)
                | _not_attempted(NO_CC_0, blocked_by=CC_BY)
                | _written(HOLDER)
                | _not_attempted(DATA_SETTINGS, blocked_by=CC_BY)
            )
        )

    def test_another_failed_license_does_not_block_the_data_settings(self, existing: Mock) -> None:
        refused = Failure(MissingRight(context=BORIS))
        existing.enable_media_license.side_effect = [Success(Written(context=CC_BY)), refused]
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == Success(
            _report(
                _written(CC_BY)
                | {BORIS: refused}
                | _not_attempted(NO_CC_0, blocked_by=BORIS)
                | _written(HOLDER, DATA_SETTINGS)
            )
        )

    def test_a_defect_of_a_write_stops_the_run(self, existing: Mock) -> None:
        existing.allow_copyright_holder.side_effect = DEFECT
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == _stopped(
            _written(CC_BY, BORIS, NO_CC_0)
            | {HOLDER: Failure(OutcomeUnknown(context=HOLDER))}
            | _not_attempted(DATA_SETTINGS, blocked_by=None)
        )

    def test_each_entry_has_a_progress_event(self, existing: Mock) -> None:  # noqa: ARG002
        events: list[Progress[Any, Any]] = []
        report = set_legal_settings(SESSION, SHORTCODE, SETTINGS, on_progress=events.append).expect()
        assert tuple(x.entry for x in events) == report.entries
        assert [(x.done, x.total) for x in events] == [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5)]

    def test_a_defect_of_the_read_stops_before_the_writes(self, primitives: Mock) -> None:
        primitives.read_legal_settings.side_effect = DEFECT
        assert set_legal_settings(SESSION, SHORTCODE, SETTINGS) == _stopped({})


@pytest.mark.parametrize("operation", [create_project, create_or_skip_project])
class TestBothVariants:
    def test_all_problems_of_the_input_at_once(self, primitives: Mock, operation: Callable[..., object]) -> None:
        settings = legal_settings(data_license=License.CC_0_1_0)
        problems = (
            ProblemDetails(detail=InvalidShortcode(shortcode="99"), context=ProjectContext(shortcode="99")),
            ProblemDetails(
                detail=DataLicenseNotCreativeCommons(data_license=License.CC_0_1_0),
                context=LegalSettingsContext(shortcode="99"),
            ),
        )
        assert operation(SESSION, replace(PROJECT, shortcode="99"), settings) == Failure(
            InvalidInput(context=ProjectContext(shortcode="99"), problems=problems)
        )
        assert primitives.mock_calls == []

    def test_a_new_project_with_all_settings(self, primitives: Mock, operation: Callable[..., object]) -> None:
        expected = _report(_project(CREATED) | _written(*SETTING_STEPS))
        assert operation(SESSION, PROJECT, SETTINGS) == Success(expected)
        create = call.create_project(SESSION, PROJECT, enabled_media_licenses=SETTINGS.enabled_media_licenses)
        assert primitives.mock_calls == [create, *WRITE_CALLS]

    def test_a_new_project_without_settings(self, primitives: Mock, operation: Callable[..., object]) -> None:
        assert operation(SESSION, PROJECT) == Success(_report(_project(CREATED)))
        assert primitives.mock_calls == [call.create_project(SESSION, PROJECT, enabled_media_licenses=())]

    def test_a_rejected_project_blocks_each_setting(self, primitives: Mock, operation: Callable[..., object]) -> None:
        primitives.create_project.return_value = REJECTED
        expected = _report(_project(REJECTED) | _not_attempted(*SETTING_STEPS, blocked_by=CONTEXT))
        assert operation(SESSION, PROJECT, SETTINGS) == Success(expected)
        assert primitives.enable_media_license.mock_calls == []

    def test_a_defect_of_the_project(self, primitives: Mock, operation: Callable[..., object]) -> None:
        primitives.create_project.side_effect = DEFECT
        assert operation(SESSION, PROJECT, SETTINGS) == _stopped(
            _project(Failure(OutcomeUnknown(context=CONTEXT))) | _not_attempted(*SETTING_STEPS, blocked_by=None)
        )

    def test_a_defect_of_a_setting_keeps_the_project_in_the_report(
        self, primitives: Mock, operation: Callable[..., object]
    ) -> None:
        primitives.set_data_legal_settings.side_effect = DEFECT
        assert operation(SESSION, PROJECT, SETTINGS) == _stopped(
            _project(CREATED)
            | _written(CC_BY, BORIS, HOLDER)
            | {DATA_SETTINGS: Failure(OutcomeUnknown(context=DATA_SETTINGS))}
        )

    def test_the_progress_counts_all_steps_in_one_run(
        self,
        primitives: Mock,  # noqa: ARG002
        operation: Callable[..., object],
    ) -> None:
        events: list[Progress[Any, Any]] = []
        operation(SESSION, PROJECT, SETTINGS, on_progress=events.append)
        assert [(x.done, x.total) for x in events] == [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5)]

    def test_each_blocked_setting_has_a_progress_event(
        self, primitives: Mock, operation: Callable[..., Result[Report[Any, Any], Any]]
    ) -> None:
        primitives.create_project.return_value = REJECTED
        events: list[Progress[Any, Any]] = []
        report = operation(SESSION, PROJECT, SETTINGS, on_progress=events.append).expect_report()
        assert tuple(x.entry for x in events) == report.entries
        assert [(x.done, x.total) for x in events] == [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5)]


def test_a_new_project_needs_no_read(primitives: Mock) -> None:
    create_or_skip_project(SESSION, PROJECT, SETTINGS).expect()
    primitives.read_legal_settings.assert_not_called()


class TestAProjectThatExists:
    def test_create_project_changes_nothing(self, existing: Mock) -> None:
        expected = _report(_project(EXISTS) | _not_attempted(*SETTING_STEPS, blocked_by=CONTEXT))
        assert create_project(SESSION, PROJECT, SETTINGS) == Success(expected)
        assert [x[0] for x in existing.mock_calls] == ["create_project"]

    @pytest.mark.parametrize("settings", [SETTINGS, None])
    def test_create_or_skip_project_changes_nothing(
        self, existing: Mock, settings: ProjectLegalSettings | None
    ) -> None:
        events: list[Progress[Any, Any]] = []
        result = create_or_skip_project(SESSION, PROJECT, settings, on_progress=events.append)
        skipped = Existing(context=CONTEXT, iri=IRI)
        assert result == Success(_report(_project(Success(skipped))))
        assert result.expect().succeeded == (skipped,)
        assert [(x.done, x.total) for x in events] == [(1, 1)]
        assert [x[0] for x in existing.mock_calls] == ["create_project"]


def test_the_type_of_each_report_holds_only_what_the_operation_gives(primitives: Mock) -> None:
    """mypy checks `assert_type`."""
    strict = create_project(SESSION, PROJECT).expect()
    assert_type(strict, Report[Created | Written, AlreadyExists | NotFound | MissingRight | Rejected])
    skip = create_or_skip_project(SESSION, PROJECT).expect()
    assert_type(skip, Report[Created | Existing | Written, NotFound | MissingRight | Rejected])
    primitives.read_legal_settings.return_value = Success(LegalSettingsOnServer())
    settings = set_legal_settings(SESSION, SHORTCODE, SETTINGS).expect()
    assert_type(settings, Report[Written, NotFound | MissingRight | Rejected])
