"""What a default permission of the server grants for each visibility."""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

from dsp_vre._constants import KNOWN_USER
from dsp_vre._constants import PROJECT_ADMIN
from dsp_vre._constants import PROJECT_MEMBER
from dsp_vre._constants import UNKNOWN_USER
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Mapping

type Grants = tuple[tuple[str, str], ...]
"""The pairs of a permission and a group: `CR` changes the rights, `D` deletes, `V` views, `RV` views with a limit."""

_PRIVATE: Grants = (("CR", PROJECT_ADMIN), ("D", PROJECT_MEMBER))
_PUBLIC: Grants = (*_PRIVATE, ("V", KNOWN_USER), ("V", UNKNOWN_USER))
_LIMITED_VIEW: Grants = (*_PRIVATE, ("RV", KNOWN_USER), ("RV", UNKNOWN_USER))

GRANTS: Mapping[Visibility | FileVisibility, Grants] = {
    Visibility.PRIVATE: _PRIVATE,
    Visibility.PUBLIC: _PUBLIC,
    FileVisibility.PRIVATE: _PRIVATE,
    FileVisibility.PUBLIC: _PUBLIC,
    FileVisibility.LIMITED_VIEW: _LIMITED_VIEW,
}


def serialise_grants(visibility: Visibility | FileVisibility) -> list[dict[str, Any]]:
    return [
        {"additionalInformation": group, "name": name, "permissionCode": None} for name, group in GRANTS[visibility]
    ]
