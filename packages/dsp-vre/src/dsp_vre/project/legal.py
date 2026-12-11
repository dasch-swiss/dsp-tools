"""The legal settings of a project: their factory and the operation. A project admin sets them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._create.progress import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_parsed import license_iri
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.legal_info_client_live import LegalInfoClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.models.contexts import LegalSetting
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import Success
from dsp_vre.project.models.legal_settings import ProjectLegalSettings

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.project.models.legal_settings import License

# the key of each setting in the resource-side legal info of the server
_SERVER_KEYS = {
    LegalSetting.DATA_LICENSE: "dataLicense",
    LegalSetting.DATA_COPYRIGHT_HOLDER: "dataCopyrightHolder",
    LegalSetting.DEFAULT_DATA_AUTHORSHIP: "defaultDataAuthorship",
}


@dataclass(frozen=True, kw_only=True)
class _LegalWrites:
    """
    What `set_legal_settings()` writes. `resource_info` is the complete resource-side legal info to send:
    the values on the server and the new values. `None`: no new value.
    `copyright_holder` is a new data copyright holder. The server must allow it first.
    """

    licenses: tuple[tuple[License, bool], ...]
    fields: tuple[LegalSetting, ...]
    resource_info: dict[str, Any] | None
    copyright_holder: str | None
    skipped: tuple[SkippedItem, ...]


def settings(
    *,
    enabled_media_licenses: Sequence[License] = (),
    data_license: License | None = None,
    data_copyright_holder: str | None = None,
    default_data_authorship: Sequence[str] = (),
) -> ProjectLegalSettings:
    """Build the legal settings of a project."""
    return ProjectLegalSettings(
        enabled_media_licenses=to_tuple(enabled_media_licenses, "enabled_media_licenses"),
        data_license=data_license,
        data_copyright_holder=data_copyright_holder,
        default_data_authorship=to_tuple(default_data_authorship, "default_data_authorship"),
    )


def set_legal_settings(
    session: Session,
    *,
    shortcode: str,
    settings: ProjectLegalSettings,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Set the legal settings of the project. The project must exist.
    Each setting that the server has is skipped: the result reports it, the server keeps its value.
    An enabled license is skipped. Adds a new copyright holder to the allowed ones first.
    `Success` lists only the skipped settings.
    """
    if problems := settings.validate(ProjectContext(shortcode=shortcode)):
        return Failure(problems=problems)
    client = LegalInfoClientLive(session.server, shortcode, session.authentication)
    try:
        ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
        on_server = client.get_resource_side_legal_info()
        enabled = frozenset(x["id"] for x in client.get_licenses_of_a_project(enabled_only=True))
    except ProjectNotFoundError:
        return Failure(problems=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode=shortcode)),))
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    planned = _legal_writes(shortcode, settings, on_server, enabled)
    tracker = StepTracker(
        send=on_progress or ignore_event,
        step=ProgressStep.LEGAL_SETTINGS,
        total=len(planned.licenses) + len(planned.fields),
    )
    tracker.start()
    try:
        _write(planned, client, tracker)
    except SERVER_ERRORS as error:
        return PartialSuccess(skipped=planned.skipped, failed=(server_problem(error, session.server),))
    return Success(skipped=planned.skipped)


def _legal_writes(
    shortcode: str, settings: ProjectLegalSettings, on_server: dict[str, Any], enabled: frozenset[str]
) -> _LegalWrites:
    licenses = tuple((x, license_iri(x) in enabled) for x in settings.enabled_media_licenses)
    given = {setting: value for setting, value in _given_values(settings).items() if value}
    new = {_SERVER_KEYS[setting]: value for setting, value in given.items() if not on_server[_SERVER_KEYS[setting]]}
    skipped_licenses = (
        LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.ENABLED_MEDIA_LICENSE, media_license=x)
        for x, is_enabled in licenses
        if is_enabled
    )
    skipped_fields = (LegalSettingsContext(shortcode=shortcode, setting=x) for x in given if _SERVER_KEYS[x] not in new)
    return _LegalWrites(
        licenses=licenses,
        fields=tuple(given),
        resource_info=on_server | new if new else None,
        copyright_holder=settings.data_copyright_holder
        if _SERVER_KEYS[LegalSetting.DATA_COPYRIGHT_HOLDER] in new
        else None,
        skipped=tuple(SkippedItem(context=x) for x in (*skipped_licenses, *skipped_fields)),
    )


def _given_values(settings: ProjectLegalSettings) -> dict[LegalSetting, str | list[str] | None]:
    """The values of the input, in the format of the server."""
    data_license = settings.data_license
    return {
        LegalSetting.DATA_LICENSE: None if data_license is None else license_iri(data_license),
        LegalSetting.DATA_COPYRIGHT_HOLDER: settings.data_copyright_holder,
        LegalSetting.DEFAULT_DATA_AUTHORSHIP: list(settings.default_data_authorship),
    }


def _write(planned: _LegalWrites, client: LegalInfoClientLive, tracker: StepTracker) -> None:
    for media_license, is_enabled in planned.licenses:
        if not is_enabled:
            client.enable_license(license_iri(media_license))
        tracker.item_done()
    if planned.copyright_holder:
        client.post_copyright_holders([planned.copyright_holder])
    if planned.resource_info:
        client.set_resource_side_legal_info(planned.resource_info)
    for _ in planned.fields:
        tracker.item_done()
