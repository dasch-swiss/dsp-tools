from dsp_vre.data_model.models.cardinality import Cardinality
from dsp_vre.data_model.models.cardinality import CardinalityNumber
from dsp_vre.models.names import PropertyName


def test_cardinality_names_its_property_with_property_name() -> None:
    title = PropertyName(data_model="biblio", name="title")
    assert Cardinality(property_name=title, cardinality=CardinalityNumber.ONE).property_name == title
