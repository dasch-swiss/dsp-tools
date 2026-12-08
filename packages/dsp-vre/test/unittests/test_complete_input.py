import pytest

from dsp_vre.complete_input import check_complete_input
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.data_model.models.properties import Property
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.names import names


def test_project_input_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)shortcode expects.*classes expects.*memberships expects"):
        ProjectInput(shortcode=1, classes=["Book"], memberships=("jdoe",))  # type: ignore[arg-type]


def test_existing_items_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)data_models expects.*plain_classes expects"):
        ExistingItems(data_models={"biblio"}, plain_classes=frozenset({"biblio:Book"}))  # type: ignore[arg-type]


BIBLIO = names("biblio")
LABELS = Labels(en="Label")
DATA_MODEL = data_models.data_model(name="biblio", label="Bibliography")
TITLE = properties.text_one_line(data_model="biblio", name="title", labels=LABELS)
BOOK = classes.plain(data_model="biblio", name="Book", labels=LABELS)


def _unresolved(target: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=UnresolvedReference(target=target), context=context)


def test_valid_input_has_no_problems() -> None:
    page = classes.image(
        data_model="biblio",
        name="Page",
        labels=LABELS,
        project_super_classes=(BIBLIO.cls("Book"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=BIBLIO.cls("Book"),
    )
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, page), properties=(TITLE,))
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def test_class_references_resolve_on_the_server() -> None:
    page = classes.image(
        data_model="biblio",
        name="Page",
        labels=LABELS,
        project_super_classes=(BIBLIO.cls("Book"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=BIBLIO.cls("Book"),
    )
    existing = ExistingItems(
        data_models=frozenset({"biblio"}),
        plain_classes=frozenset({BIBLIO.cls("Book")}),
        properties=frozenset({BIBLIO.prop("title")}),
    )
    assert check_complete_input(ProjectInput(shortcode="0854", classes=(page,)), existing=existing) == ()


def test_class_references_do_not_resolve() -> None:
    page = classes.image(
        data_model="biblio",
        name="Page",
        labels=LABELS,
        project_super_classes=(BIBLIO.cls("Document"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=BIBLIO.cls("Book"),
    )
    result = check_complete_input(ProjectInput(shortcode="0854", classes=(page,)), existing=ExistingItems())
    context = BIBLIO.cls("Page")
    assert result == (
        _unresolved("biblio", context),
        _unresolved("biblio:Document", context),
        _unresolved("biblio:Book", context),
        _unresolved("biblio:title", context),
    )


def _property_with_all_references() -> tuple[Property, ...]:
    link = properties.link(
        data_model="biblio",
        name="hasAuthor",
        labels=LABELS,
        subject_class=BIBLIO.cls("Book"),
        project_super_properties=(BIBLIO.prop("title"),),
        target_restriction=BIBLIO.cls("Person"),
    )
    genre = properties.controlled_vocabulary(
        data_model="biblio",
        name="hasGenre",
        labels=LABELS,
        controlled_vocabulary=ControlledVocabularyRef(name="genres"),
    )
    return link, genre


def test_property_references_resolve_in_the_input() -> None:
    person = classes.plain(data_model="biblio", name="Person", labels=LABELS)
    genres = controlled_vocabularies.controlled_vocabulary(
        name="genres", labels=LABELS, comments=Comments(en="Genres"), nodes=()
    )
    project_input = ProjectInput(
        shortcode="0854",
        controlled_vocabularies=(genres,),
        data_models=(DATA_MODEL,),
        classes=(BOOK, person),
        properties=(TITLE, *_property_with_all_references()),
    )
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def test_property_references_resolve_on_the_server() -> None:
    existing = ExistingItems(
        data_models=frozenset({"biblio"}),
        plain_classes=frozenset({BIBLIO.cls("Book"), BIBLIO.cls("Person")}),
        properties=frozenset({BIBLIO.prop("title")}),
        controlled_vocabularies=frozenset({"genres"}),
    )
    project_input = ProjectInput(shortcode="0854", properties=_property_with_all_references())
    assert check_complete_input(project_input, existing=existing) == ()


def test_property_references_do_not_resolve() -> None:
    project_input = ProjectInput(shortcode="0854", properties=_property_with_all_references())
    result = check_complete_input(project_input, existing=ExistingItems())
    link_context, genre_context = BIBLIO.prop("hasAuthor"), BIBLIO.prop("hasGenre")
    assert result == (
        _unresolved("biblio", link_context),
        _unresolved("biblio:Book", link_context),
        _unresolved("biblio:Person", link_context),
        _unresolved("biblio:title", link_context),
        _unresolved("biblio", genre_context),
        _unresolved("genres", genre_context),
    )
