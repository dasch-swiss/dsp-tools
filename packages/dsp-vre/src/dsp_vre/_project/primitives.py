"""
The primitives of the project and its legal settings: each function does one write, or reads what a write needs.

The server has one request for each kind of legal setting: a license, an allowed copyright holder, and the settings of
the data. Each request can fail on its own, thus each one has a primitive.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any
from typing import Literal
from urllib.parse import quote

from dsp_vre._core.http import call
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.results import Written
from dsp_vre._core.refusals import explaining_read
from dsp_vre._core.refusals import project_fields
from dsp_vre._core.refusals import project_path
from dsp_vre._core.refusals import refused_create
from dsp_vre._core.refusals import refused_in_project
from dsp_vre._create import to_parsed
from dsp_vre._create.serialisation.project import serialise_project
from dsp_vre._models.contexts import LegalSetting
from dsp_vre._models.contexts import LegalSettingsContext
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre._project.models.legal_settings_on_server import DataLegalSettings
from dsp_vre._project.models.legal_settings_on_server import LegalSettingsOnServer

if TYPE_CHECKING:
    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import MissingRight
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import Rejected
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.legal_settings import License
    from dsp_vre._project.models.problems import ProjectProblem
    from dsp_vre._project.models.project import Project


def read_project(session: Session, shortcode: str) -> Result[ProjectHandle, NotFound]:
    """
    Read the handle of the project, for the writes that take it.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    project = project_fields(session, shortcode)
    if isinstance(project, Failure):
        return project
    return Success(ProjectHandle(server=session.server, shortcode=shortcode, iri=project.value.text("id")))


def project_or_read(session: Session, shortcode: str, project: ProjectHandle | None) -> Result[ProjectHandle, NotFound]:
    """
    The handle that the caller of a primitive passed. Read it if there is none, or if it is of another project.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    if project and (project.server, project.shortcode) == (session.server, shortcode):
        return Success(project)
    return read_project(session, shortcode)


def read_legal_settings(session: Session, shortcode: str) -> Result[LegalSettingsOnServer, NotFound]:
    """
    Read the enabled licenses and the legal settings of the data. Needs no right.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    project = project_fields(session, shortcode)
    if isinstance(project, Failure):
        return project
    fields = project.value
    data = DataLegalSettings(
        license_iri=fields.optional_text("dataLicense"),
        copyright_holder=fields.optional_text("dataCopyrightHolder"),
        default_authorship=fields.optional_texts("defaultDataAuthorship"),
    )
    return Success(LegalSettingsOnServer(enabled_license_iris=fields.texts("enabledLicenses"), data=data))


def create_project(
    session: Session, project: Project, *, enabled_media_licenses: tuple[License, ...] = ()
) -> Result[Created, AlreadyExists | MissingRight | Rejected]:
    """
    Create the project with its enabled licenses. Without licenses, the server enables the licenses that it recommends.
    Needs a system admin.
    A project exists if a project on the server has its shortcode. A shortname that is in use is `Rejected`.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = project.as_context()
    parsed = to_parsed.project_metadata(project, enabled_media_licenses)
    answer = call(session, "POST", "/admin/projects", payload=serialise_project(parsed))
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("project", "id")))
    return refused_create(
        answer, context, lambda: _find_project(session, project.shortcode), needs=RequiredRole.SYSTEM_ADMIN
    )


def enable_media_license(session: Session, shortcode: str, media_license: License) -> Result[Written, ProjectProblem]:
    """
    Enable one license for the files of the project. Needs a project admin.
    The server also accepts a license that is enabled, and does not tell the difference.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    return _switch_license(session, shortcode, media_license, "enable", LegalSetting.ENABLED_MEDIA_LICENSE)


def disable_media_license(session: Session, shortcode: str, media_license: License) -> Result[Written, ProjectProblem]:
    """
    Disable one license for the files of the project. Needs a project admin.
    The server also accepts a license that is not enabled, and does not tell the difference.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    return _switch_license(session, shortcode, media_license, "disable", LegalSetting.DISABLED_MEDIA_LICENSE)


def allow_copyright_holder(session: Session, shortcode: str, copyright_holder: str) -> Result[Written, ProjectProblem]:
    """
    Add one copyright holder to the allowed copyright holders of the project. Needs a project admin.
    The server also accepts a holder that is allowed, and does not tell the difference.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    context = LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.ALLOWED_COPYRIGHT_HOLDER)
    return _write_setting(session, "POST", "copyright-holders", context, {"data": [copyright_holder]})


def set_data_legal_settings(
    session: Session, shortcode: str, settings: DataLegalSettings
) -> Result[Written, ProjectProblem]:
    """
    Replace the three legal settings of the data of the project. A setting without a value deletes the value on the
    server. Needs a project admin.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    payload = {
        "dataLicense": settings.license_iri,
        "dataCopyrightHolder": settings.copyright_holder,
        "defaultDataAuthorship": list(settings.default_authorship),
    }
    context = LegalSettingsContext(shortcode=shortcode, setting=LegalSetting.DATA_SETTINGS)
    return _write_setting(session, "PUT", "resource", context, payload)


def _switch_license(
    session: Session,
    shortcode: str,
    media_license: License,
    action: Literal["enable", "disable"],
    setting: LegalSetting,
) -> Result[Written, ProjectProblem]:
    context = LegalSettingsContext(shortcode=shortcode, setting=setting, media_license=media_license)
    license_iri = quote(to_parsed.license_iri(media_license), safe="")
    return _write_setting(session, "PUT", f"licenses/{license_iri}/{action}", context)


def _write_setting(
    session: Session,
    method: Literal["POST", "PUT"],
    route: str,
    context: LegalSettingsContext,
    payload: dict[str, Any] | None = None,
) -> Result[Written, ProjectProblem]:
    answer = call(session, method, f"{project_path(context.shortcode)}/legal-info/{route}", payload=payload)
    if answer.ok:
        return Success(Written(context=context))
    return refused_in_project(session, context.shortcode, answer, context, needs=RequiredRole.PROJECT_ADMIN)


def _find_project(session: Session, shortcode: str) -> str | None:
    answer = explaining_read(session, project_path(shortcode))
    return answer.json().text("project", "id") if answer.ok else None
