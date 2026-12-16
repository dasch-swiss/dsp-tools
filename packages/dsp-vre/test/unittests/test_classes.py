from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre import vre_data_model
from dsp_vre._data_model.models import classes as models
from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import ExternalIri
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_data_model import ResourceClass
from dsp_vre.vre_data_model import names
from dsp_vre.vre_permissions import FileVisibility
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_results import DuplicateCardinality
from dsp_vre.vre_results import FileVisibilityOnPrivateClass
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import LimitedViewNotAllowed
from dsp_vre.vre_results import MissingLanguage
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_texts import Comment
from dsp_vre.vre_texts import Label

NAME = ClassName(data_model="biblio", name="Letter")
BOOK = ClassName(data_model="biblio", name="Book")
TITLE = PropertyName(data_model="biblio", name="title")
NOTE = PropertyName(data_model="biblio", name="note")
CRM_DOCUMENT = ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/E31_Document")

# factory, dataclass, the fields that only this kind has
FACTORIES: list[tuple[Callable[..., ResourceClass], type[ResourceClass], dict[str, Any]]] = [
    (vre_data_model.audio_class, models.AudioClass, {"file_visibility": FileVisibility.PRIVATE}),
    (
        vre_data_model.compressed_archive_class,
        models.CompressedArchiveClass,
        {"file_visibility": FileVisibility.PRIVATE},
    ),
    (vre_data_model.document_class, models.DocumentClass, {"file_visibility": FileVisibility.PRIVATE}),
    (
        vre_data_model.image_class,
        models.ImageClass,
        {"file_visibility": FileVisibility.PRIVATE, "part_of": vre_data_model.part_of(target=BOOK)},
    ),
    (vre_data_model.plain_class, models.PlainClass, {}),
    (vre_data_model.text_class, models.TextClass, {"file_visibility": FileVisibility.PRIVATE}),
    (vre_data_model.video_class, models.VideoClass, {"file_visibility": FileVisibility.PRIVATE}),
]
DATACLASSES = [dataclass for _, dataclass, _ in FACTORIES]
FILE_CLASSES = [dataclass for dataclass in DATACLASSES if dataclass is not models.PlainClass]
LIMITED_VIEW_CLASSES = [models.AudioClass, models.ImageClass, models.VideoClass]
NO_LIMITED_VIEW_CLASSES = [models.CompressedArchiveClass, models.DocumentClass, models.TextClass]


@pytest.mark.parametrize(("factory", "dataclass", "own_fields"), FACTORIES)
def test_factory_builds_name_and_converts_sequences(
    factory: Callable[..., ResourceClass], dataclass: type[ResourceClass], own_fields: dict[str, Any]
) -> None:
    result = factory(
        names("biblio").cls("Letter"),
        label=Label(en="Letter"),
        comment=Comment(en="A letter."),
        project_super_classes=[BOOK],
        external_mappings=[CRM_DOCUMENT],
        cardinalities=[vre_data_model.one_cardinality(TITLE)],
        visibility=Visibility.PRIVATE,
        **own_fields,
    )
    expected = dataclass(
        name=NAME,
        label=Label(en="Letter"),
        comment=Comment(en="A letter."),
        project_super_classes=(BOOK,),
        external_mappings=(CRM_DOCUMENT,),
        cardinalities=(vre_data_model.one_cardinality(TITLE),),
        visibility=Visibility.PRIVATE,
        **own_fields,
    )
    assert result == expected


@pytest.mark.parametrize("factory", [factory for factory, _, _ in FACTORIES])
def test_factory_string_for_sequence_raises(factory: Callable[..., ResourceClass]) -> None:
    with pytest.raises(TypeError, match="project_super_classes expects"):
        factory(names("biblio").cls("Letter"), label=Label(en="Letter"), project_super_classes="Book")


@pytest.mark.parametrize("factory", [factory for factory, _, _ in FACTORIES])
def test_factory_string_for_name_raises(factory: Callable[..., ResourceClass]) -> None:
    with pytest.raises(TypeError, match="name expects ClassName"):
        factory("Letter", label=Label(en="Letter"))


@pytest.mark.parametrize("dataclass", DATACLASSES)
def test_all_wrong_shared_fields_are_in_one_error(dataclass: type[ResourceClass]) -> None:
    with pytest.raises(TypeError, match=r"(?s)label expects.*cardinalities expects.*visibility expects"):
        dataclass(name=NAME, label="Letter", cardinalities=(TITLE,), visibility="PUBLIC")  # type: ignore[arg-type]


@pytest.mark.parametrize("dataclass", FILE_CLASSES)
def test_wrong_type_for_file_visibility_raises(dataclass: type[ResourceClass]) -> None:
    with pytest.raises(TypeError, match="file_visibility expects"):
        dataclass(name=NAME, label=Label(en="Letter"), file_visibility=Visibility.PRIVATE)  # type: ignore[call-arg, arg-type]


def test_image_wrong_type_for_part_of_raises() -> None:
    with pytest.raises(TypeError, match="part_of expects"):
        models.ImageClass(name=NAME, label=Label(en="Page"), part_of="Book")  # type: ignore[arg-type]


@pytest.mark.parametrize("dataclass", DATACLASSES)
def test_as_context_is_the_name(dataclass: type[ResourceClass]) -> None:
    assert dataclass(name=NAME, label=Label(en="Letter")).as_context() == NAME


@pytest.mark.parametrize(("dataclass", "own_fields"), [(dataclass, own) for _, dataclass, own in FACTORIES])
def test_valid_class_has_no_problems(dataclass: type[ResourceClass], own_fields: dict[str, Any]) -> None:
    cls = dataclass(
        name=NAME,
        label=Label(en="Letter"),
        comment=Comment(en="A letter."),
        project_super_classes=(BOOK,),
        external_mappings=(CRM_DOCUMENT,),
        cardinalities=(vre_data_model.one_cardinality(TITLE), vre_data_model.one_cardinality(NOTE)),
        **own_fields,
    )
    assert cls.validate() == ()


@pytest.mark.parametrize("dataclass", DATACLASSES)
def test_problems_get_the_name_as_context(dataclass: type[ResourceClass]) -> None:
    name = ClassName(data_model="biblio", name="1Letter")
    cls = dataclass(
        name=name,
        label=Label(),
        external_mappings=(ExternalIri(iri="crm:E31"),),
        cardinalities=(vre_data_model.one_cardinality(TITLE),) * 3,
    )
    expected = (
        ProblemDetails(detail=InvalidFormat(field="name", value="1Letter"), context=name),
        ProblemDetails(detail=MissingLanguage(field="label"), context=name),
        ProblemDetails(detail=InvalidFormat(field="iri", value="crm:E31"), context=name),
        ProblemDetails(detail=DuplicateCardinality(property_name=TITLE), context=name),
    )
    assert cls.validate() == expected


@pytest.mark.parametrize("dataclass", LIMITED_VIEW_CLASSES)
def test_limited_view_is_allowed(dataclass: type[ResourceClass]) -> None:
    cls = dataclass(name=NAME, label=Label(en="Letter"), file_visibility=FileVisibility.LIMITED_VIEW)  # type: ignore[call-arg]
    assert cls.validate() == ()


@pytest.mark.parametrize("dataclass", NO_LIMITED_VIEW_CLASSES)
def test_limited_view_is_not_allowed(dataclass: type[ResourceClass]) -> None:
    cls = dataclass(name=NAME, label=Label(en="Letter"), file_visibility=FileVisibility.LIMITED_VIEW)  # type: ignore[call-arg]
    assert cls.validate() == (ProblemDetails(detail=LimitedViewNotAllowed(), context=NAME),)


@pytest.mark.parametrize("dataclass", FILE_CLASSES)
def test_file_visibility_on_private_class(dataclass: type[ResourceClass]) -> None:
    cls = dataclass(  # type: ignore[call-arg]
        name=NAME, label=Label(en="Letter"), visibility=Visibility.PRIVATE, file_visibility=FileVisibility.PUBLIC
    )
    expected = (
        ProblemDetails(detail=FileVisibilityOnPrivateClass(file_visibility=FileVisibility.PUBLIC), context=NAME),
    )
    assert cls.validate() == expected


class TestPartOf:
    def test_factory_builds_the_dataclass(self) -> None:
        seqnum = vre_data_model.seqnum_property(names("biblio").prop("pageNumber"), label=Label(en="Page number"))
        is_part_of = vre_data_model.is_part_of_property(names("biblio").prop("isPartOfBook"), label=Label(en="Book"))
        result = vre_data_model.part_of(target=BOOK, is_part_of=is_part_of, seqnum=seqnum)
        assert result == models.PartOf(target=BOOK, is_part_of=is_part_of, seqnum=seqnum)

    def test_without_custom_properties_has_no_problems(self) -> None:
        assert vre_data_model.part_of(target=BOOK).validate() == ()

    @pytest.mark.parametrize("field", ["target", "is_part_of", "seqnum"])
    def test_wrong_type_raises(self, field: str) -> None:
        with pytest.raises(TypeError, match=f"{field} expects"):
            models.PartOf(**{"target": BOOK, field: "Book"})  # type: ignore[arg-type]

    def test_the_image_class_reports_the_problems_of_its_part_properties(self) -> None:
        bad_name = PropertyName(data_model="biblio", name="1position")
        seqnum = vre_data_model.seqnum_property(names("biblio").prop("1position"), label=Label(en="Position"))
        is_part_of = vre_data_model.is_part_of_property(names("biblio").prop("isPartOfBook"), label=Label())
        page = vre_data_model.image_class(
            names("biblio").cls("Page"),
            label=Label(en="Page"),
            part_of=vre_data_model.part_of(target=BOOK, is_part_of=is_part_of, seqnum=seqnum),
        )
        problems = page.validate()
        assert [(type(p.detail), p.context) for p in problems] == [
            (MissingLanguage, PropertyName(data_model="biblio", name="isPartOfBook")),
            (InvalidFormat, bad_name),
        ]
