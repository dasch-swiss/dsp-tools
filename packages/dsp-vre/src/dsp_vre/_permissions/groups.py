"""Custom groups of a project: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.users import Group

if TYPE_CHECKING:
    from dsp_vre._models.texts import Description


def group(*, name: str, description: Description) -> Group:
    """
    Build a custom group for [`add_group`][dsp_vre.vre_permissions.add_group]. A membership refers to the custom group
    by its name.

    Args:
        name: Unique in the project. Allowed characters: letters, digits, spaces, `_`, `-` and `.`.
        description: The description of the custom group.

    Returns:
        The custom group.
    """
    return Group(name=name, description=description)
