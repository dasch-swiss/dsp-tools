import griffe

from scripts.vre_enum_members import EnumMembersExtension

_CODE = '''
from enum import Enum
from enum import auto


class Step(Enum):
    """The steps."""

    PROJECT = auto()
    USERS = auto()


class Plain:
    """Not an enum."""

    LIMIT = 3
'''


def _module() -> griffe.Module:
    extensions = griffe.load_extensions(EnumMembersExtension)
    with griffe.temporary_visited_module(_CODE, extensions=extensions) as module:
        return module


def _docstring(name: str) -> str:
    docstring = _module()[name].docstring
    assert docstring is not None
    value: str = docstring.value
    return value


def test_an_enum_lists_its_members_in_their_order() -> None:
    assert _docstring("Step") == "The steps.\n\nThe members, in their order:\n\n- `PROJECT`\n- `USERS`"


def test_a_class_that_is_not_an_enum_is_unchanged() -> None:
    assert _docstring("Plain") == "Not an enum."
