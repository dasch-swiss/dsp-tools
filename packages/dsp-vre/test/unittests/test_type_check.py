import pytest

from dsp_vre._models._type_check import frozenset_type_error
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error


def test_type_error_correct_value() -> None:
    assert type_error("a", str, "text") is None


def test_type_error_wrong_type() -> None:
    assert type_error(1, str, "text") == "text expects str, got 1"


def test_type_error_wrong_type_for_union() -> None:
    assert type_error(1, str | None, "text") == "text expects str | None, got 1"


def test_type_error_none_for_non_optional_type() -> None:
    assert type_error(None, str, "text") is not None


def test_type_error_none_for_optional_type() -> None:
    assert type_error(None, str | None, "text") is None


def test_tuple_type_error_correct_value() -> None:
    assert tuple_type_error(("a", "b"), str, "items") is None


def test_tuple_type_error_wrong_item() -> None:
    assert tuple_type_error(("a", 1), str, "items") == "items expects a tuple of str, got ('a', 1)"


def test_tuple_type_error_list_for_tuple() -> None:
    assert tuple_type_error(["a"], str, "items") is not None


class Sample:
    pass


def test_raise_type_errors_without_errors() -> None:
    raise_type_errors(Sample(), [None, None])


def test_raise_type_errors_lists_all_messages() -> None:
    expected = "Sample has fields with a wrong type:\n- first\n- second"
    with pytest.raises(TypeError) as error:
        raise_type_errors(Sample(), ["first", None, "second"])
    assert str(error.value) == expected


def test_type_error_bool_for_int() -> None:
    assert type_error(True, int, "number") == "number expects int, got True"


def test_type_error_bool_for_optional_int() -> None:
    assert type_error(False, int | None, "number") is not None


def test_type_error_bool_for_bool() -> None:
    assert type_error(True, bool, "flag") is None


def test_tuple_type_error_bool_item_for_int() -> None:
    assert tuple_type_error((1, True), int, "numbers") is not None


def test_tuple_type_error_union_item() -> None:
    assert tuple_type_error(("a", 1), str | int, "items") is None


def test_frozenset_type_error_correct_value() -> None:
    assert frozenset_type_error(frozenset({"a"}), str, "items") is None


def test_frozenset_type_error_wrong_item() -> None:
    assert frozenset_type_error(frozenset({1}), str, "items") == "items expects a frozenset of str, got frozenset({1})"


def test_frozenset_type_error_set_for_frozenset() -> None:
    assert frozenset_type_error({"a"}, str, "items") is not None
