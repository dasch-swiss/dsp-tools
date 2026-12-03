import pytest

from dsp_vre.utils.sequences import to_tuple


def test_list_becomes_tuple() -> None:
    assert to_tuple(["a", "b"]) == ("a", "b")


def test_tuple_stays_tuple() -> None:
    assert to_tuple(("a",)) == ("a",)


def test_empty() -> None:
    assert to_tuple([]) == ()


def test_string_raises() -> None:
    with pytest.raises(TypeError, match="not a single string"):
        to_tuple("art")
