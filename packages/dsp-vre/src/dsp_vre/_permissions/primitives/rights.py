"""The primitive that reads the roles of the user of the session."""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import quote

from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import SYSTEM_ADMIN
from dsp_vre._constants import SYSTEM_PROJECT
from dsp_vre._core.http import call
from dsp_vre._core.refusals import known_answer
from dsp_vre._permissions.models.user_rights import UserRights

if TYPE_CHECKING:
    from dsp_vre._models.session import Session


def read_user_rights(session: Session) -> UserRights:
    """
    Read the roles of the user of the session. Needs no right. The user exists, because the server accepts its login.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    path = f"/admin/users/email/{quote(session.authentication.email, safe='')}"
    answer = known_answer(call(session, "GET", path))
    groups = answer.json().nested("user", "permissions", "groupsPerProject")
    return UserRights(
        is_system_admin=SYSTEM_ADMIN in groups.optional_texts(SYSTEM_PROJECT),
        admin_of=frozenset(x for x in groups.content if PROJECT_ADMIN in groups.texts(x)),
    )
