"""Custom groups of a project: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.users import Group

if TYPE_CHECKING:
    from dsp_vre._models.texts import Description


def group(*, name: str, description: Description) -> Group:
    """Build a custom group."""
    return Group(name=name, description=description)
