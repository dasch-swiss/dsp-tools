"""Custom groups of a project: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._permissions.models.users import Group

if TYPE_CHECKING:
    from dsp_vre._models.texts import Description


def group(*, name: str, description: Description) -> Group:
    """
    Build a custom group for
    [`create_or_skip_groups`][dsp_vre.vre_permissions.create_or_skip_groups]. A membership refers to the custom group by
    its name.

    Args:
        name: Unique on the server, also across projects. Allowed characters: letters, digits, spaces, `_`, `-` and `.`.
        description: The description of the custom group.

    Returns:
        The custom group.
    """
    return Group(name=name, description=description)
