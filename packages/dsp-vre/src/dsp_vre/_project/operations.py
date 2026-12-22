"""
The operations create the project and write its legal settings.
[`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] in `vre_permissions` writes the
permission settings of the project.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

from dsp_vre._core.models.errors import DefectError
from dsp_vre._core.models.errors import UnsupportedDataError
from dsp_vre._core.models.problems import Stopped
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.validation import invalid_input
from dsp_vre._models.contexts import LegalSetting
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._project import primitives
from dsp_vre._project.models.legal_settings import License
from dsp_vre._project.models.legal_settings_on_server import DataLegalSettings
from dsp_vre._project.models.legal_settings_on_server import LegalSettingsOnServer
from dsp_vre._serialisation.to_parsed import license_iri

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Never

    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import InvalidInput
    from dsp_vre._core.models.problems import MissingRight
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import Rejected
    from dsp_vre._core.models.report import Progress
    from dsp_vre._core.models.report import Report
    from dsp_vre._core.models.results import Created
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._core.models.results import Written
    from dsp_vre._core.models.step import KnownValues
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.legal_settings import ProjectLegalSettings
    from dsp_vre._project.models.problems import ProjectProblem
    from dsp_vre._project.models.project import Project

_LICENSES = {license_iri(x): x for x in License}


def create_project(
    session: Session,
    project: Project,
    legal_settings: ProjectLegalSettings | None = None,
    *,
    on_progress: Callable[[Progress[Created | Written, AlreadyExists | ProjectProblem]], None] | None = None,
) -> Result[
    Report[Created | Written, AlreadyExists | ProjectProblem],
    InvalidInput | Stopped[Created | Written, AlreadyExists | ProjectProblem],
]:
    """
    Create the project, then set its legal settings. Needs a system admin.
    A project exists if a project on the server has its shortcode. Its entry is then
    [`AlreadyExists`][dsp_vre.vre_results.AlreadyExists], and each legal setting is
    [`NotAttempted`][dsp_vre.vre_results.NotAttempted]. Thus a wrong shortcode does not change another project.
    A shortname that another project has is [`Rejected`][dsp_vre.vre_results.Rejected].

    The project gets the default permission settings of the server.
    It enables only the licenses in `enabled_media_licenses`. Without them, the server enables the licenses that it
    recommends.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        project: The project to create. Build it with [`vre_project.project`][dsp_vre.vre_project.project].
        legal_settings: The legal settings of the project. Build them with
            [`vre_project.legal_settings`][dsp_vre.vre_project.legal_settings].
            `None` keeps the default legal settings of the server.
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for the project, and one for each write of the legal settings.
        [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] lists these writes.
    """
    if invalid := _invalid_project(project, legal_settings):
        return invalid
    # The project is new, or the strict step fails and blocks each other step. Thus the plan needs no read.
    return _run_create_project(
        session,
        project,
        legal_settings,
        create=lambda _: primitives.create_project(
            session, project, enabled_media_licenses=_media_licenses(legal_settings)
        ),
        on_progress=on_progress,
    )


def create_or_skip_project(
    session: Session,
    project: Project,
    legal_settings: ProjectLegalSettings | None = None,
    *,
    on_progress: Callable[[Progress[Created | Written | Existing, ProjectProblem]], None] | None = None,
) -> Result[
    Report[Created | Written | Existing, ProjectProblem],
    InvalidInput | Stopped[Created | Written | Existing, ProjectProblem],
]:
    """
    Do the same as [`create_project`][dsp_vre.vre_project.create_project], but continue if the project exists.
    A project that exists is [`Existing`][dsp_vre.vre_results.Existing]. The operation does not change its names,
    description and keywords, and does not compare them with the input.
    If the project exists, the operation needs no right.

    The operation writes the legal settings only for a project that this call created.
    Thus a wrong shortcode does not change another project. To change the settings of a project that exists, or to
    complete the settings after a stopped run, call [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        project: The project to create. Build it with [`vre_project.project`][dsp_vre.vre_project.project].
        legal_settings: The legal settings of the project. Build them with
            [`vre_project.legal_settings`][dsp_vre.vre_project.legal_settings].
            `None` keeps the default legal settings of the server.
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for the project, and one for each write of the legal settings.
        [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] lists these writes.
        If the project exists, the report has only the entry of the project.
    """
    if invalid := _invalid_project(project, legal_settings):
        return invalid
    # The answer to this write decides the plan. A read before it can miss a project that another client creates.
    created: Result[Created | Existing, MissingRight | Rejected] | DefectError
    try:
        created = skip_existing(
            primitives.create_project(session, project, enabled_media_licenses=_media_licenses(legal_settings))
        )
    except DefectError as defect:
        created = defect
    exists = isinstance(created, Success) and isinstance(created.value, Existing)

    def report_created(_: KnownValues) -> Result[Created | Existing, MissingRight | Rejected]:
        if isinstance(created, DefectError):
            raise created
        return created

    return _run_create_project(
        session, project, None if exists else legal_settings, create=report_created, on_progress=on_progress
    )


def set_legal_settings(
    session: Session,
    shortcode: str,
    settings: ProjectLegalSettings,
    *,
    on_progress: Callable[[Progress[Written, ProjectProblem]], None] | None = None,
) -> Result[Report[Written, ProjectProblem], InvalidInput | NotFound | Stopped[Written, ProjectProblem]]:
    """
    Set the legal settings of the project. The project must exist. Needs a project admin or a system admin.
    A setting of the input replaces the value on the server. The server keeps the value of a setting that you omit.

    These are the writes, each with one entry in the report:

    - Enable each license of `enabled_media_licenses`.
    - Disable each other license that the project enables. If the run cannot enable a license, it disables none.
    - Add the data copyright holder to the allowed copyright holders of the project. The server cannot remove an allowed
      copyright holder, thus the old one stays allowed.
    - Set the license, the copyright holder and the default authorship of the data together. This write needs
      the copyright holder, and the data license if the input also enables this license.

    If the project enables a license that [`License`][dsp_vre.vre_project.License] does not have, and the input has
    `enabled_media_licenses`, the operation writes nothing. The problem is [`Stopped`][dsp_vre.vre_results.Stopped]
    with an [`UnsupportedDataError`][dsp_vre.vre_results.UnsupportedDataError].
    Omit `enabled_media_licenses` to set the other settings.

    The entry of a value that the server had before is also [`Written`][dsp_vre.vre_results.Written].
    If another user changes the settings of the data during the run, the operation can overwrite the change.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        settings: The legal settings to set. Build them with
            [`vre_project.legal_settings`][dsp_vre.vre_project.legal_settings].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each write. If the input has no setting, the report is empty.
    """
    context = ProjectContext(shortcode=shortcode)
    if invalid := invalid_input(context, settings.validate(context)):
        return invalid
    on_server = _read_legal_settings(session, context, settings)
    if isinstance(on_server, Failure):
        return on_server
    steps = _legal_steps(session, shortcode, settings, on_server.value)
    return run_steps(context, steps, on_progress=on_progress)


def _invalid_project(project: Project, legal_settings: ProjectLegalSettings | None) -> Failure[InvalidInput] | None:
    context = project.as_context()
    legal_problems = legal_settings.validate(context) if legal_settings else ()
    return invalid_input(context, project.validate() + legal_problems)


def _media_licenses(legal_settings: ProjectLegalSettings | None) -> tuple[License, ...]:
    return legal_settings.enabled_media_licenses if legal_settings else ()


def _run_create_project[A: Created | Existing, P: Problem](
    session: Session,
    project: Project,
    legal_settings: ProjectLegalSettings | None,
    *,
    create: Callable[[KnownValues], Result[A, P]],
    on_progress: Callable[[Progress[A | Written, P | ProjectProblem]], None] | None,
) -> Result[Report[A | Written, P | ProjectProblem], Stopped[A | Written, P | ProjectProblem]]:
    """One plan for a new project and its legal settings. `create` gives the outcome of the project."""
    context = project.as_context()
    steps: list[Step[A | Written, P | ProjectProblem]] = [Step(context=context, item=context, run=create)]
    if legal_settings:
        steps.extend(
            _legal_steps(session, project.shortcode, legal_settings, LegalSettingsOnServer(), needs=(context,))
        )
    return run_steps(context, steps, on_progress=on_progress)


def _read_legal_settings(
    session: Session, context: ProjectContext, settings: ProjectLegalSettings
) -> Result[LegalSettingsOnServer, NotFound | Stopped[Never, Never]]:
    """The read also stops the run if `settings` replaces the licenses, and the package does not know an enabled one."""

    def read() -> Result[LegalSettingsOnServer, NotFound]:
        on_server = primitives.read_legal_settings(session, context.shortcode)
        if isinstance(on_server, Success) and settings.enabled_media_licenses:
            unknown = [x for x in on_server.value.enabled_license_iris if x not in _LICENSES]
            if unknown:
                raise UnsupportedDataError(
                    f"The project {context.shortcode} enables licenses that the package does not know, "
                    f"thus it cannot replace them: {', '.join(unknown)}"
                )
        return on_server

    return read_or_stop(context, read)


def _legal_steps(
    session: Session,
    shortcode: str,
    settings: ProjectLegalSettings,
    on_server: LegalSettingsOnServer,
    *,
    needs: tuple[Context, ...] = (),
) -> list[Step[Written, ProjectProblem]]:
    """`needs` is what each of these steps needs, for example the project if the same plan creates it."""
    return [
        *_license_steps(session, shortcode, settings.enabled_media_licenses, on_server, needs),
        *_data_steps(session, shortcode, settings, on_server.data, needs),
    ]


def _license_steps(
    session: Session,
    shortcode: str,
    media_licenses: tuple[License, ...],
    on_server: LegalSettingsOnServer,
    needs: tuple[Context, ...],
) -> list[Step[Written, ProjectProblem]]:
    """
    A license of the server is disabled only after all licenses of the input are enabled.
    Thus a failure never leaves the project without a license.
    """
    if not media_licenses:
        return []
    item = LegalSettingsContext(shortcode=shortcode)
    enable = [
        _step(_enabled(shortcode, x), item, partial(primitives.enable_media_license, session, shortcode, x), needs)
        for x in dict.fromkeys(media_licenses)
    ]
    others = [x for iri in on_server.enabled_license_iris if (x := _LICENSES[iri]) not in media_licenses]
    disable = [
        _step(
            LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.DISABLED_MEDIA_LICENSE, media_license=x),
            item,
            partial(primitives.disable_media_license, session, shortcode, x),
            (*needs, *(step.context for step in enable)),
        )
        for x in others
    ]
    return [*enable, *disable]


def _data_steps(
    session: Session,
    shortcode: str,
    settings: ProjectLegalSettings,
    on_server: DataLegalSettings,
    needs: tuple[Context, ...],
) -> list[Step[Written, ProjectProblem]]:
    """
    The server replaces all settings of the data together. Thus the write repeats the values that the input omits.
    """
    holder = settings.data_copyright_holder
    if not (settings.data_license or holder or settings.default_data_authorship):
        return []
    item = LegalSettingsContext(shortcode=shortcode)
    steps: list[Step[Written, ProjectProblem]] = []
    needs_of_data = list(needs)
    if settings.data_license in settings.enabled_media_licenses:
        needs_of_data.append(_enabled(shortcode, settings.data_license))
    if holder:
        allowed = LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.ALLOWED_COPYRIGHT_HOLDER)
        needs_of_data.append(allowed)
        steps.append(
            _step(allowed, item, partial(primitives.allow_copyright_holder, session, shortcode, holder), needs)
        )

    data = DataLegalSettings(
        license_iri=license_iri(settings.data_license) if settings.data_license else on_server.license_iri,
        copyright_holder=holder or on_server.copyright_holder,
        default_authorship=settings.default_data_authorship or on_server.default_authorship,
    )
    context = LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.DATA_SETTINGS)
    write = partial(primitives.set_data_legal_settings, session, shortcode, data)
    steps.append(_step(context, item, write, tuple(needs_of_data)))
    return steps


def _step[A: Done, P: Problem](
    context: Context, item: Context, write: Callable[[], Result[A, P]], needs: tuple[Context, ...] = ()
) -> Step[A, P]:
    """A step that uses no known value."""
    return Step(context=context, item=item, run=lambda _: write(), needs=needs)


def _enabled(shortcode: str, media_license: License | None) -> LegalSettingsContext:
    return LegalSettingsContext(
        shortcode=shortcode, setting=LegalSetting.ENABLED_MEDIA_LICENSE, media_license=media_license
    )
