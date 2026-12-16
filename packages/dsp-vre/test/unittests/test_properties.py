from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre import vre_data_model
from dsp_vre._data_model.models import properties as models
from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import ControlledVocabularyRef
from dsp_vre.vre_data_model import ExternalIri
from dsp_vre.vre_data_model import Property
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_data_model import names
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_results import EmptyText
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import MissingLanguage
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_texts import Comment
from dsp_vre.vre_texts import Label
from dsp_vre.vre_texts import Language

NAME = PropertyName(data_model="biblio", name="hasAuthor")
PERSON = ClassName(data_model="biblio", name="Person")
CRM_AUTHOR = ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/P14_carried_out_by")
GENRES = ControlledVocabularyRef(name="genres")

# factory, dataclass, the fields that only this kind has
FACTORIES: list[tuple[Callable[..., Property], type[Property], dict[str, Any]]] = [
    (vre_data_model.boolean_property, models.BooleanProperty, {}),
    (vre_data_model.color_property, models.ColorProperty, {}),
    (vre_data_model.comment_property, models.CommentProperty, {}),
    (
        vre_data_model.controlled_vocabulary_property,
        models.ControlledVocabularyProperty,
        {"controlled_vocabulary": GENRES},
    ),
    (vre_data_model.date_property, models.DateProperty, {}),
    (vre_data_model.decimal_property, models.DecimalProperty, {}),
    (vre_data_model.geolocation_property, models.GeolocationProperty, {}),
    (vre_data_model.geoname_property, models.GeonameProperty, {}),
    (vre_data_model.integer_property, models.IntegerProperty, {}),
    (vre_data_model.link_property, models.LinkProperty, {"target_restriction": PERSON}),
    (
        vre_data_model.link_to_class_with_file_property,
        models.LinkToClassWithFileProperty,
        {"target_restriction": PERSON},
    ),
    (vre_data_model.region_preview_property, models.RegionPreviewProperty, {}),
    (vre_data_model.text_formatted_property, models.TextFormattedProperty, {}),
    (vre_data_model.text_multi_line_property, models.TextMultiLineProperty, {}),
    (vre_data_model.text_one_line_property, models.TextOneLineProperty, {}),
    (vre_data_model.time_property, models.TimeProperty, {}),
    (vre_data_model.uri_property, models.UriProperty, {}),
]
DATACLASSES = [(dataclass, own_fields) for _, dataclass, own_fields in FACTORIES]


@pytest.mark.parametrize(("factory", "dataclass", "own_fields"), FACTORIES)
def test_factory_builds_name_and_converts_sequences(
    factory: Callable[..., Property], dataclass: type[Property], own_fields: dict[str, Any]
) -> None:
    result = factory(
        names("biblio").prop("hasAuthor"),
        label=Label(en="Author"),
        comment=Comment(en="The author."),
        subject_class=PERSON,
        project_super_properties=[PropertyName(data_model="biblio", name="hasPerson")],
        external_mappings=[CRM_AUTHOR],
        visibility=Visibility.PRIVATE,
        **own_fields,
    )
    expected = dataclass(
        name=NAME,
        label=Label(en="Author"),
        comment=Comment(en="The author."),
        subject_class=PERSON,
        project_super_properties=(PropertyName(data_model="biblio", name="hasPerson"),),
        external_mappings=(CRM_AUTHOR,),
        visibility=Visibility.PRIVATE,
        **own_fields,
    )
    assert result == expected


@pytest.mark.parametrize(("factory", "dataclass", "own_fields"), FACTORIES)
def test_factory_string_for_sequence_raises(
    factory: Callable[..., Property],
    dataclass: type[Property],  # noqa: ARG001  # parametrized together with the factory
    own_fields: dict[str, Any],
) -> None:
    with pytest.raises(TypeError, match="external_mappings expects"):
        factory(names("biblio").prop("hasAuthor"), label=Label(en="Author"), external_mappings="iri", **own_fields)


@pytest.mark.parametrize(("factory", "dataclass", "own_fields"), FACTORIES)
def test_factory_string_for_name_raises(
    factory: Callable[..., Property],
    dataclass: type[Property],  # noqa: ARG001  # parametrized together with the factory
    own_fields: dict[str, Any],
) -> None:
    with pytest.raises(TypeError, match="name expects PropertyName"):
        factory("hasAuthor", label=Label(en="Author"), **own_fields)


@pytest.mark.parametrize(("dataclass", "own_fields"), DATACLASSES)
def test_all_wrong_shared_fields_are_in_one_error(dataclass: type[Property], own_fields: dict[str, Any]) -> None:
    with pytest.raises(TypeError, match=r"(?s)label expects.*subject_class expects.*visibility expects"):
        dataclass(name=NAME, label="Author", subject_class=NAME, visibility="PUBLIC", **own_fields)  # type: ignore[arg-type]


@pytest.mark.parametrize(("dataclass", "own_fields"), DATACLASSES)
def test_as_context_is_the_name(dataclass: type[Property], own_fields: dict[str, Any]) -> None:
    assert dataclass(name=NAME, label=Label(en="Author"), **own_fields).as_context() == NAME


@pytest.mark.parametrize(("dataclass", "own_fields"), DATACLASSES)
def test_valid_property_has_no_problems(dataclass: type[Property], own_fields: dict[str, Any]) -> None:
    prop = dataclass(
        name=NAME,
        label=Label(en="Author"),
        comment=Comment(en="The author of the book."),
        external_mappings=(CRM_AUTHOR,),
        **own_fields,
    )
    assert prop.validate() == ()


@pytest.mark.parametrize(("dataclass", "own_fields"), DATACLASSES)
def test_problems_get_the_name_as_context(dataclass: type[Property], own_fields: dict[str, Any]) -> None:
    name = PropertyName(data_model="biblio", name="1author")
    prop = dataclass(
        name=name,
        label=Label(),
        comment=Comment(de=" "),
        external_mappings=(ExternalIri(iri="crm:P14"),),
        **own_fields,
    )
    expected = (
        ProblemDetails(detail=InvalidFormat(field="name", value="1author"), context=name),
        ProblemDetails(detail=MissingLanguage(field="label"), context=name),
        ProblemDetails(detail=EmptyText(field="comment", language=Language.DE), context=name),
        ProblemDetails(detail=InvalidFormat(field="iri", value="crm:P14"), context=name),
    )
    assert prop.validate() == expected


@pytest.mark.parametrize("dataclass", [models.LinkProperty, models.LinkToClassWithFileProperty])
def test_link_wrong_type_for_target_restriction_raises(
    dataclass: type[models.LinkProperty | models.LinkToClassWithFileProperty],
) -> None:
    with pytest.raises(TypeError, match="target_restriction expects"):
        dataclass(name=NAME, label=Label(en="Author"), target_restriction=NAME)  # type: ignore[arg-type]


@pytest.mark.parametrize("dataclass", [models.LinkProperty, models.LinkToClassWithFileProperty])
def test_link_target_restriction_defaults_to_any_resource(
    dataclass: type[models.LinkProperty | models.LinkToClassWithFileProperty],
) -> None:
    assert dataclass(name=NAME, label=Label(en="Author")).target_restriction is None


def test_controlled_vocabulary_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="controlled_vocabulary expects"):
        models.ControlledVocabularyProperty(name=NAME, label=Label(en="Genre"), controlled_vocabulary="genres")  # type: ignore[arg-type]


# the two properties of `PartOf`: they have no subject class and no project super properties
PART_FACTORIES: list[tuple[Callable[..., Any], type]] = [
    (vre_data_model.is_part_of_property, models.IsPartOfProperty),
    (vre_data_model.seqnum_property, models.SeqnumProperty),
]


@pytest.mark.parametrize(("factory", "dataclass"), PART_FACTORIES)
def test_part_property_factory_builds_name(factory: Callable[..., Any], dataclass: type) -> None:
    result = factory(
        names("biblio").prop("hasAuthor"),
        label=Label(en="Author"),
        comment=Comment(en="The author."),
        external_mappings=[CRM_AUTHOR],
        visibility=Visibility.PRIVATE,
    )
    assert result == dataclass(
        name=NAME,
        label=Label(en="Author"),
        comment=Comment(en="The author."),
        external_mappings=(CRM_AUTHOR,),
        visibility=Visibility.PRIVATE,
    )
    assert result.as_context() == NAME
    assert result.validate() == ()


@pytest.mark.parametrize("dataclass", [dataclass for _, dataclass in PART_FACTORIES])
def test_part_property_problems_get_the_name_as_context(dataclass: type) -> None:
    result = dataclass(name=PropertyName(data_model="biblio", name="1position"), label=Label())
    context = PropertyName(data_model="biblio", name="1position")
    assert [type(p.detail) for p in result.validate()] == [InvalidFormat, MissingLanguage]
    assert {p.context for p in result.validate()} == {context}


@pytest.mark.parametrize("dataclass", [dataclass for _, dataclass in PART_FACTORIES])
def test_part_property_wrong_type_raises(dataclass: type) -> None:
    with pytest.raises(TypeError, match="label expects"):
        dataclass(name=NAME, label="Author")
