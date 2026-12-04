import pytest

from dsp_vre.validation.type_checks import check_tuple_of
from dsp_vre.validation.type_checks import check_type


def test_check_type_accepts_correct_type() -> None:
    check_type("Book", str, field="name")


def test_check_type_accepts_one_of_several_types() -> None:
    check_type(None, (str, type(None)), field="en")


def test_check_type_raises_with_field_and_value() -> None:
    with pytest.raises(TypeError, match=r"^name must be str, not int: 1$"):
        check_type(1, str, field="name")


def test_check_tuple_of_accepts_tuple_of_items() -> None:
    check_tuple_of(("a", "b"), str, field="keywords")


def test_check_tuple_of_raises_for_list() -> None:
    with pytest.raises(TypeError, match=r"^keywords must be tuple, not list"):
        check_tuple_of(["a"], str, field="keywords")


def test_check_tuple_of_raises_for_wrong_item() -> None:
    with pytest.raises(TypeError, match=r"^keywords\[1\] must be str, not int: 2$"):
        check_tuple_of(("a", 2), str, field="keywords")
