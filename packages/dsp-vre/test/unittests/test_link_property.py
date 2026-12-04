import pytest

from dsp_vre.data_model import properties
from dsp_vre.data_model.models.properties import LinkProperty
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ExternalIri
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import Language

NAME = PropertyName(data_model="biblio", name="hasAuthor")
PERSON = ClassName(data_model="biblio", name="Person")
CRM_AUTHOR = ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/P14_carried_out_by")


def test_link_builds_name_and_converts_sequences() -> None:
    result = properties.link(
        data_model="biblio",
        name="hasAuthor",
        labels=Labels(en="Author"),
        external_mappings=[CRM_AUTHOR],
        target_restriction=PERSON,
    )
    expected = LinkProperty(
        name=NAME, labels=Labels(en="Author"), external_mappings=(CRM_AUTHOR,), target_restriction=PERSON
    )
    assert result == expected


def test_link_string_for_sequence_raises() -> None:
    with pytest.raises(TypeError, match="external_mappings expects"):
        properties.link(data_model="biblio", name="hasAuthor", labels=Labels(en="Author"), external_mappings="iri")  # type: ignore[arg-type]


def test_link_wrong_type_for_target_restriction_raises() -> None:
    with pytest.raises(TypeError, match="target_restriction expects"):
        properties.link(data_model="biblio", name="hasAuthor", labels=Labels(en="Author"), target_restriction=NAME)  # type: ignore[arg-type]


def test_all_wrong_fields_are_in_one_error() -> None:
    with pytest.raises(TypeError, match=r"(?s)labels expects.*target_restriction expects"):
        LinkProperty(name=NAME, labels="Author", target_restriction=NAME)  # type: ignore[arg-type]


def test_as_context_is_the_name() -> None:
    assert LinkProperty(name=NAME, labels=Labels(en="Author")).as_context() == NAME


def test_valid_link_has_no_problems() -> None:
    prop = LinkProperty(
        name=NAME,
        labels=Labels(en="Author"),
        comments=Comments(en="The author of the book."),
        subject_class=ClassName(data_model="biblio", name="Book"),
        project_super_properties=(PropertyName(data_model="biblio", name="hasPerson"),),
        external_mappings=(CRM_AUTHOR,),
        target_restriction=PERSON,
    )
    assert prop.validate() == ()


def test_text_problems_get_the_name_as_context() -> None:
    prop = LinkProperty(name=NAME, labels=Labels(), comments=Comments(de=" "))
    expected = (
        ProblemDetails(detail=MissingLanguage(field="labels"), context=NAME),
        ProblemDetails(detail=EmptyText(field="comments", language=Language.DE), context=NAME),
    )
    assert prop.validate() == expected
