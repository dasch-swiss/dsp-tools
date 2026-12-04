import pytest

from dsp_vre import names
from dsp_vre import refs
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import DataModelNames
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.refs import ExternalIri

PARENT = DataModelContext(data_model="biblio")


def test_class_name_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="- name expects"):
        ClassName(data_model="biblio", name=1)  # type: ignore[arg-type]


def test_property_name_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="data_model expects"):
        PropertyName(data_model=None, name="title")  # type: ignore[arg-type]


def test_external_iri_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="iri expects"):
        ExternalIri(iri=1)  # type: ignore[arg-type]


def test_controlled_vocabulary_ref_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="name expects"):
        ControlledVocabularyRef(name=1)  # type: ignore[arg-type]


def test_data_model_names_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="data_model expects"):
        DataModelNames(data_model=1)  # type: ignore[arg-type]


@pytest.mark.parametrize("name_type", [ClassName, PropertyName])
def test_valid_name_has_no_problems(name_type: type[ClassName | PropertyName]) -> None:
    assert name_type(data_model="biblio", name="Book").validate(PARENT) == ()


@pytest.mark.parametrize("name_type", [ClassName, PropertyName])
def test_invalid_name_has_one_problem_for_each_field(name_type: type[ClassName | PropertyName]) -> None:
    expected = (
        ProblemDetails(detail=InvalidFormat(field="data_model", value="bib lio"), context=PARENT),
        ProblemDetails(detail=InvalidFormat(field="name", value="1Book"), context=PARENT),
    )
    assert name_type(data_model="bib lio", name="1Book").validate(PARENT) == expected


def test_valid_external_iri() -> None:
    assert ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/E31_Document").validate() == ()


def test_invalid_external_iri() -> None:
    expected = (ProblemDetails(detail=InvalidFormat(field="iri", value="crm:E31"), context=PARENT),)
    assert ExternalIri(iri="crm:E31").validate(PARENT) == expected


def test_valid_controlled_vocabulary_ref() -> None:
    assert ControlledVocabularyRef(name="colours").validate() == ()


def test_empty_controlled_vocabulary_ref() -> None:
    assert ControlledVocabularyRef(name=" ").validate() == (ProblemDetails(detail=EmptyValue(field="name")),)


def test_names_binds_the_data_model() -> None:
    biblio = names.names("biblio")
    assert biblio.cls("Book") == ClassName(data_model="biblio", name="Book")
    assert biblio.prop("title") == PropertyName(data_model="biblio", name="title")


def test_class_name_factory() -> None:
    assert names.class_name(data_model="biblio", name="Book") == ClassName(data_model="biblio", name="Book")


def test_property_name_factory() -> None:
    expected = PropertyName(data_model="biblio", name="title")
    assert names.property_name(data_model="biblio", name="title") == expected


def test_controlled_vocabulary_ref_factory() -> None:
    assert refs.controlled_vocabulary_ref(name="colours") == ControlledVocabularyRef(name="colours")


def test_external_iri_factory() -> None:
    assert refs.external_iri(iri="http://example.org/a") == ExternalIri(iri="http://example.org/a")
