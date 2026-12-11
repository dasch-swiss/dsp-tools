"""The rights of the current user (ADR principle 10)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create._rdf import KNORA_ADMIN_PREFIX
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.group_user_clients_live import UserClientLive
from dsp_vre.clients.project_client_live import ProjectClientLive
from dsp_vre.models.results import Failure
from dsp_vre.permissions.models.rights import Operation

if TYPE_CHECKING:
    from dsp_vre.models.session import Session

# The sets follow the rights of the server. Known mismatch: `add_user` and `add_membership` read all users,
# which only a system admin can do. Thus they fail for a project admin and for each other user.
# each user can create a user that is not a system admin
_FOR_EACH_USER = frozenset({Operation.ADD_USER})
_FOR_A_PROJECT_ADMIN = frozenset(Operation) - {Operation.CREATE_PROJECT}
_SYSTEM_PROJECT = f"{KNORA_ADMIN_PREFIX}SystemProject"
_SYSTEM_ADMIN = f"{KNORA_ADMIN_PREFIX}SystemAdmin"
_PROJECT_ADMIN = f"{KNORA_ADMIN_PREFIX}ProjectAdmin"


def allowed_operations(session: Session, *, shortcode: str) -> frozenset[Operation] | Failure:
    """
    Return the operations that the current user can do in the project.
    A system admin can do all operations, a project admin all except `CREATE_PROJECT`, each user `ADD_USER`.
    If the project does not exist, only the operations that need no project: `CREATE_PROJECT` and `ADD_USER`.
    """
    auth = session.authentication
    try:
        user = UserClientLive(session.server, auth).get_user_by_email(auth.email)
        project_iri = _project_iri(session, shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    groups = user.get("permissions", {}).get("groupsPerProject", {})
    if _SYSTEM_ADMIN in groups.get(_SYSTEM_PROJECT, []):
        return frozenset(Operation) if project_iri else frozenset({Operation.CREATE_PROJECT, Operation.ADD_USER})
    if project_iri and _PROJECT_ADMIN in groups.get(project_iri, []):
        return _FOR_A_PROJECT_ADMIN
    return _FOR_EACH_USER


def _project_iri(session: Session, shortcode: str) -> str | None:
    try:
        return ProjectClientLive(session.server, session.authentication).get_project_iri(shortcode)
    except ProjectNotFoundError:
        return None
