"""
The operations create the project and write its legal settings.
[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] in `vre_permissions` writes the
permission settings of the project.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._create import writes
from dsp_vre._create.existing import read_project_iri
from dsp_vre._create.models.legal import LegalWrites
from dsp_vre._create.models.steps import StepTracker
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_parsed import license_iri
from dsp_vre._models.contexts import LegalSetting
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.results import PartialSuccess
from dsp_vre._models.results import ProgressStep
from dsp_vre._models.results import SkippedItem
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.results import SummarySuccess
from dsp_vre._project.models.legal_settings import ProjectLegalSettings
from dsp_vre._project.models.project import Project
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.legal_info_client_live import LegalInfoClientLive

if TYPE_CHECKING:
    from collections.abc import Callable

    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import SummaryResult
    from dsp_vre._models.session import Session


def create_project(
    session: Session, *, project: Project, on_progress: Callable[[ProgressEvent], None] | None = None
) -> SummaryResult:
    """
    Create the project on the server. Needs a system admin.
    Writes no legal settings and no permission settings. The project gets the defaults of the server.
    For example, the server enables the licenses that it recommends.
    A project with the shortcode on the server is a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] with
    [`ProjectAlreadyExists`][dsp_vre.vre_results.ProjectAlreadyExists].
    A project with the shortname on the server is a [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] with
    [`RejectedByServer`][dsp_vre.vre_results.RejectedByServer].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        project: The project to create. Build it with [`vre_project.project`][dsp_vre.vre_project.project].
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    if problems := project.validate():
        return SummaryFailure(problems=problems)
    try:
        created = writes.new_project(project, session, on_progress or ignore_event)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    if isinstance(created, SummaryFailure):
        return created
    _, step = created
    return SummarySuccess(created=step.created)


# the key of each setting in the resource-side legal info of the server
_SERVER_KEYS = {
    LegalSetting.DATA_LICENSE: "dataLicense",
    LegalSetting.DATA_COPYRIGHT_HOLDER: "dataCopyrightHolder",
    LegalSetting.DEFAULT_DATA_AUTHORSHIP: "defaultDataAuthorship",
}


def set_legal_settings(
    session: Session,
    *,
    shortcode: str,
    settings: ProjectLegalSettings,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Set the legal settings of the project. Needs a project admin or a system admin.
    If the server has a value for a setting, the setting exists. The run skips the setting and keeps the server value.
    A license that the project enabled before exists. The run disables no license.
    The run adds a new copyright holder to the allowed copyright holders of the project, then sets it.
    [`SummarySuccess`][dsp_vre.vre_results.SummarySuccess] has no `created` items, only `skipped` items.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the result is a
            [`SummaryFailure`][dsp_vre.vre_results.SummaryFailure] with
            [`ProjectNotFound`][dsp_vre.vre_results.ProjectNotFound].
        settings: The legal settings to set. Build them with [`legal_settings`][dsp_vre.vre_project.legal_settings].
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    if problems := settings.validate(ProjectContext(shortcode=shortcode)):
        return SummaryFailure(problems=problems)
    if isinstance(iri := read_project_iri(session, shortcode), SummaryFailure):
        return iri
    client = LegalInfoClientLive(session.server, shortcode, session.authentication)
    try:
        on_server = client.get_resource_side_legal_info()
        enabled = frozenset(x["id"] for x in client.get_licenses_of_a_project(enabled_only=True))
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    planned = _legal_writes(shortcode, settings, on_server, enabled)
    tracker = StepTracker(
        send=on_progress or ignore_event,
        step=ProgressStep.LEGAL_SETTINGS,
        total=len(settings.enabled_media_licenses) + len(_given_values(settings)),
    )
    tracker.start()
    try:
        _write(planned, client, tracker)
    except SERVER_ERRORS as error:
        return PartialSuccess(skipped=planned.skipped, failed=(server_problem(error, session.server),))
    return SummarySuccess(skipped=planned.skipped)


def _legal_writes(
    shortcode: str, settings: ProjectLegalSettings, on_server: dict[str, Any], enabled: frozenset[str]
) -> LegalWrites:
    given = _given_values(settings)
    new = {_SERVER_KEYS[setting]: value for setting, value in given.items() if not on_server[_SERVER_KEYS[setting]]}
    skipped_licenses = (
        LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.ENABLED_MEDIA_LICENSE, media_license=x)
        for x in settings.enabled_media_licenses
        if license_iri(x) in enabled
    )
    skipped_fields = (LegalSettingsContext(shortcode=shortcode, setting=x) for x in given if _SERVER_KEYS[x] not in new)
    return LegalWrites(
        licenses_to_enable=tuple(x for x in settings.enabled_media_licenses if license_iri(x) not in enabled),
        resource_info=on_server | new if new else None,
        copyright_holder=settings.data_copyright_holder
        if _SERVER_KEYS[LegalSetting.DATA_COPYRIGHT_HOLDER] in new
        else None,
        skipped=tuple(SkippedItem(context=x) for x in (*skipped_licenses, *skipped_fields)),
    )


def _given_values(settings: ProjectLegalSettings) -> dict[LegalSetting, str | list[str]]:
    """The settings that the input gives, in the format of the server."""
    data_license = settings.data_license
    values = {
        LegalSetting.DATA_LICENSE: None if data_license is None else license_iri(data_license),
        LegalSetting.DATA_COPYRIGHT_HOLDER: settings.data_copyright_holder,
        LegalSetting.DEFAULT_DATA_AUTHORSHIP: list(settings.default_data_authorship),
    }
    return {setting: value for setting, value in values.items() if value}


def _write(planned: LegalWrites, client: LegalInfoClientLive, tracker: StepTracker) -> None:
    """A skipped item is done at once. The settings are done after the request that writes them all."""
    for _ in planned.skipped:
        tracker.item_done()
    for media_license in planned.licenses_to_enable:
        client.enable_license(license_iri(media_license))
        tracker.item_done()
    if planned.copyright_holder:
        client.post_copyright_holders([planned.copyright_holder])
    if planned.resource_info:
        client.set_resource_side_legal_info(planned.resource_info)
    while tracker.done < tracker.total:
        tracker.item_done()
