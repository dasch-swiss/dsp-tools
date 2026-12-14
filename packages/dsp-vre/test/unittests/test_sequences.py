import pytest

from dsp_vre._sequences import to_tuple


def test_list_becomes_tuple() -> None:
    assert to_tuple(["a", "b"], "items") == ("a", "b")


def test_string_raises() -> None:
    with pytest.raises(TypeError, match="items"):
        to_tuple("ab", "items")
