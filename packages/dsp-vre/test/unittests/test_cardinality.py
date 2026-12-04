import pytest

from dsp_vre.data_model import cardinalities
from dsp_vre.data_model.models.cardinality import Cardinality
from dsp_vre.data_model.models.cardinality import CardinalityNumber
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.permissions.models.visibility import Visibility

TITLE = PropertyName(data_model="biblio", name="title")


def test_cardinality_names_its_property_with_property_name() -> None:
    assert Cardinality(property_name=TITLE, cardinality=CardinalityNumber.ONE).property_name == TITLE


def test_one_sets_number_and_default_visibility() -> None:
    expected = Cardinality(property_name=TITLE, cardinality=CardinalityNumber.ONE, visibility=Visibility.PUBLIC)
    assert cardinalities.one(TITLE) == expected


def test_one_passes_visibility() -> None:
    assert cardinalities.one(TITLE, visibility=Visibility.PRIVATE).visibility == Visibility.PRIVATE


def test_property_name_as_string_raises() -> None:
    with pytest.raises(TypeError, match="property_name expects"):
        cardinalities.one("biblio:title")  # type: ignore[arg-type]


def test_class_name_for_property_name_raises() -> None:
    with pytest.raises(TypeError, match="property_name expects"):
        cardinalities.one(ClassName(data_model="biblio", name="title"))  # type: ignore[arg-type]
