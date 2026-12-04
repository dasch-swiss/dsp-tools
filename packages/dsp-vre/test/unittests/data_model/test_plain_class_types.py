from typing import Any

import pytest

from dsp_vre.data_model.models import Labels
from dsp_vre.data_model.models import PlainClass


def test_labels_with_wrong_type() -> None:
    with pytest.raises(TypeError, match=r"^Labels\.en must be str or NoneType, not int: 1$"):
        Labels(en=1)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"name": 1}, r"^PlainClass\.name must be str"),
        ({"labels": "Book"}, r"^PlainClass\.labels must be Labels"),
        ({"cardinalities": "title"}, r"^PlainClass\.cardinalities must be tuple"),
        ({"cardinalities": ("title",)}, r"^PlainClass\.cardinalities\[0\] must be Cardinality"),
    ],
)
def test_plain_class_with_wrong_type(kwargs: dict[str, Any], message: str) -> None:
    valid: dict[str, Any] = {"name": "Book", "labels": Labels(en="Book")}
    with pytest.raises(TypeError, match=message):
        PlainClass(**(valid | kwargs))
