"""
A griffe extension for the docs of dsp-vre: the docstring of an enum lists its members.

The members have no docstrings, thus the docs do not show them on their own.
"""

from typing import Any

import griffe

_ENUM_BASES = frozenset({"Enum", "enum.Enum"})


class EnumMembersExtension(griffe.Extension):
    """Append the members of each enum to its docstring, in the order of the source."""

    def on_class_members(self, *, cls: griffe.Class, **kwargs: Any) -> None:  # noqa: ARG002  # the hook gets more arguments than it uses
        if not _ENUM_BASES & {str(base) for base in cls.bases}:
            return
        names = [name for name, member in cls.members.items() if member.is_attribute and not name.startswith("_")]
        section = "The members, in their order:\n\n" + "\n".join(f"- `{name}`" for name in names)
        if cls.docstring is None:
            cls.docstring = griffe.Docstring(section, parent=cls)
        else:
            cls.docstring.value = f"{cls.docstring.value}\n\n{section}"
