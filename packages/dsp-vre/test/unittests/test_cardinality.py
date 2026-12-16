from collections.abc import Callable

import pytest

from dsp_vre import vre_data_model
from dsp_vre.vre_data_model import Cardinality
from dsp_vre.vre_data_model import CardinalityNumber
from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_permissions import Visibility

TITLE = PropertyName(data_model="biblio", name="title")
BOOK = ClassName(data_model="biblio", name="Book")

FACTORIES = [
    (vre_data_model.zero_or_one_cardinality, CardinalityNumber.ZERO_OR_ONE),
    (vre_data_model.one_cardinality, CardinalityNumber.ONE),
    (vre_data_model.zero_or_more_cardinality, CardinalityNumber.ZERO_OR_MORE),
    (vre_data_model.one_or_more_cardinality, CardinalityNumber.ONE_OR_MORE),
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
        vre_data_model.one_cardinality("biblio:title")  # type: ignore[arg-type]


def test_class_name_for_property_name_raises() -> None:
    with pytest.raises(TypeError, match="property_name expects"):
        vre_data_model.one_cardinality(ClassName(data_model="biblio", name="title"))  # type: ignore[arg-type]


def test_cardinality_has_no_problems_of_its_own() -> None:
    assert vre_data_model.zero_or_more_cardinality(TITLE).validate(BOOK) == ()
