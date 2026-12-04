from collections.abc import Callable

import pytest

from dsp_vre.data_model import cardinalities
from dsp_vre.data_model.models.cardinality import Cardinality
from dsp_vre.data_model.models.cardinality import CardinalityNumber
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.permissions.models.visibility import Visibility

TITLE = PropertyName(data_model="biblio", name="title")
BOOK = ClassName(data_model="biblio", name="Book")

FACTORIES = [
    (cardinalities.zero_or_one, CardinalityNumber.ZERO_OR_ONE),
    (cardinalities.one, CardinalityNumber.ONE),
    (cardinalities.zero_or_more, CardinalityNumber.ZERO_OR_MORE),
    (cardinalities.one_or_more, CardinalityNumber.ONE_OR_MORE),
]


@pytest.mark.parametrize(("factory", "number"), FACTORIES)
def test_factory_sets_number_and_default_visibility(
    factory: Callable[..., Cardinality], number: CardinalityNumber
) -> None:
    expected = Cardinality(property_name=TITLE, cardinality=number, visibility=Visibility.PUBLIC)
    assert factory(TITLE) == expected


@pytest.mark.parametrize("factory", [factory for factory, _ in FACTORIES])
def test_factory_passes_visibility(factory: Callable[..., Cardinality]) -> None:
    assert factory(TITLE, visibility=Visibility.PRIVATE).visibility == Visibility.PRIVATE


def test_property_name_as_string_raises() -> None:
    with pytest.raises(TypeError, match="property_name expects"):
        cardinalities.one("biblio:title")  # type: ignore[arg-type]


def test_class_name_for_property_name_raises() -> None:
    with pytest.raises(TypeError, match="property_name expects"):
        cardinalities.one(ClassName(data_model="biblio", name="title"))  # type: ignore[arg-type]


def test_cardinality_has_no_problems_of_its_own() -> None:
    assert cardinalities.zero_or_more(TITLE).validate(BOOK) == ()
