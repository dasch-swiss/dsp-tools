import pytest

from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.refs import ExternalIri


def test_class_name_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="- name expects"):
        ClassName(data_model="biblio", name=1)  # type: ignore[arg-type]


def test_property_name_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="data_model expects"):
        PropertyName(data_model=None, name="title")  # type: ignore[arg-type]


def test_external_iri_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="iri expects"):
        ExternalIri(iri=1)  # type: ignore[arg-type]
