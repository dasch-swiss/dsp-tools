import pytest

from dsp_vre.complete_input import check_complete_input
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre.data_model.models.properties import Property
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import NodeContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import CircularInheritance
from dsp_vre.models.problem_types import DuplicateName
from dsp_vre.models.problem_types import FileVisibilityInPrivateProject
from dsp_vre.models.problem_types import IsPartOfWithSeveralTargets
from dsp_vre.models.problem_types import LinkTargetWithoutFile
from dsp_vre.models.problem_types import PartOfPropertyInCardinalities
from dsp_vre.models.problem_types import PartOfTargetNotPlain
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

EDITORS = Descriptions(en="Editors")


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
        part_of=classes.part_of(target=BIBLIO.cls("Book")),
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
        part_of=classes.part_of(target=BIBLIO.cls("Book")),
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
        part_of=classes.part_of(target=BIBLIO.cls("Book")),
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


def _page_part_of_photo() -> ImageClass:
    return classes.image(
        data_model="biblio", name="Page", labels=LABELS, part_of=classes.part_of(target=BIBLIO.cls("Photo"))
    )


def _link_to_book() -> LinkToClassWithFileProperty:
    return properties.link_to_class_with_file(
        data_model="biblio", name="hasScan", labels=LABELS, target_restriction=BIBLIO.cls("Book")
    )


def test_part_of_target_with_file_in_the_input() -> None:
    photo = classes.image(data_model="biblio", name="Photo", labels=LABELS)
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(photo, _page_part_of_photo()))
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (ProblemDetails(detail=PartOfTargetNotPlain(target="biblio:Photo"), context=BIBLIO.cls("Page")),)


def test_part_of_target_with_file_on_the_server() -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}), classes_with_file=frozenset({BIBLIO.cls("Photo")}))
    result = check_complete_input(ProjectInput(shortcode="0854", classes=(_page_part_of_photo(),)), existing=existing)
    assert result == (ProblemDetails(detail=PartOfTargetNotPlain(target="biblio:Photo"), context=BIBLIO.cls("Page")),)


def test_link_target_without_file_in_the_input() -> None:
    project_input = ProjectInput(
        shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK,), properties=(_link_to_book(),)
    )
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (
        ProblemDetails(detail=LinkTargetWithoutFile(target="biblio:Book"), context=BIBLIO.prop("hasScan")),
    )


def test_link_target_without_file_on_the_server() -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}), plain_classes=frozenset({BIBLIO.cls("Book")}))
    result = check_complete_input(ProjectInput(shortcode="0854", properties=(_link_to_book(),)), existing=existing)
    assert result == (
        ProblemDetails(detail=LinkTargetWithoutFile(target="biblio:Book"), context=BIBLIO.prop("hasScan")),
    )


def test_link_target_with_file_is_valid() -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}), classes_with_file=frozenset({BIBLIO.cls("Book")}))
    result = check_complete_input(ProjectInput(shortcode="0854", properties=(_link_to_book(),)), existing=existing)
    assert result == ()


def test_unresolved_kind_targets_give_only_unresolved_reference() -> None:
    project_input = ProjectInput(
        shortcode="0854", data_models=(DATA_MODEL,), classes=(_page_part_of_photo(),), properties=(_link_to_book(),)
    )
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (
        _unresolved("biblio:Photo", BIBLIO.cls("Page")),
        _unresolved("biblio:Book", BIBLIO.prop("hasScan")),
    )


def _photo(file_visibility: FileVisibility | None) -> ImageClass:
    return classes.image(data_model="biblio", name="Photo", labels=LABELS, file_visibility=file_visibility)


def _input_with_photo(project_visibility: Visibility, file_visibility: FileVisibility | None) -> ProjectInput:
    return ProjectInput(
        shortcode="0854",
        permission_settings=project_permissions.settings(visibility=project_visibility),
        data_models=(DATA_MODEL,),
        classes=(_photo(file_visibility),),
    )


@pytest.mark.parametrize("file_visibility", [FileVisibility.PUBLIC, FileVisibility.LIMITED_VIEW])
def test_open_file_visibility_in_private_project(file_visibility: FileVisibility) -> None:
    result = check_complete_input(_input_with_photo(Visibility.PRIVATE, file_visibility), existing=ExistingItems())
    expected = FileVisibilityInPrivateProject(file_visibility=file_visibility)
    assert result == (ProblemDetails(detail=expected, context=BIBLIO.cls("Photo")),)


@pytest.mark.parametrize("file_visibility", [FileVisibility.PRIVATE, None])
def test_closed_file_visibility_in_private_project_is_valid(file_visibility: FileVisibility | None) -> None:
    assert check_complete_input(_input_with_photo(Visibility.PRIVATE, file_visibility), existing=ExistingItems()) == ()


def test_public_file_visibility_in_public_project_is_valid() -> None:
    project_input = _input_with_photo(Visibility.PUBLIC, FileVisibility.PUBLIC)
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def _vocabulary(name: str, *node_names: str) -> ControlledVocabulary:
    nodes = [controlled_vocabularies.node(name=node, labels=LABELS) for node in node_names]
    return controlled_vocabularies.controlled_vocabulary(
        name=name, labels=LABELS, comments=Comments(en="Comment"), nodes=nodes
    )


def _duplicate(name: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=DuplicateName(name=name), context=context)


def test_duplicate_item_names() -> None:
    jdoe = users.user(username="jdoe", email="jdoe@example.org", given_name="J", family_name="D", password="p")
    editors = groups.group(name="editors", descriptions=EDITORS)
    genres = _vocabulary("genres")
    project_input = ProjectInput(
        shortcode="0854",
        controlled_vocabularies=(genres, genres),
        data_models=(DATA_MODEL, DATA_MODEL),
        classes=(BOOK, BOOK),
        properties=(TITLE, TITLE),
        groups=(editors, editors),
        users=(jdoe, jdoe),
    )
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (
        _duplicate("biblio", DataModelContext(data_model="biblio")),
        _duplicate("biblio:Book", BIBLIO.cls("Book")),
        _duplicate("biblio:title", BIBLIO.prop("title")),
        _duplicate("genres", ControlledVocabularyContext(controlled_vocabulary="genres")),
        _duplicate("editors", GroupContext(group="editors")),
        _duplicate("jdoe", UserContext(username="jdoe")),
    )


def test_node_name_in_two_vocabularies_of_the_input() -> None:
    project_input = ProjectInput(
        shortcode="0854", controlled_vocabularies=(_vocabulary("genres", "red"), _vocabulary("colours", "red"))
    )
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (_duplicate("red", NodeContext(node="red")),)


def test_node_name_in_the_input_and_on_the_server() -> None:
    existing = ExistingItems(controlled_vocabularies=frozenset({"colours"}), node_names=frozenset({"red"}))
    project_input = ProjectInput(shortcode="0854", controlled_vocabularies=(_vocabulary("genres", "red"),))
    result = check_complete_input(project_input, existing=existing)
    assert result == (_duplicate("red", NodeContext(node="red")),)


def test_node_names_of_a_vocabulary_on_the_server_are_not_duplicates() -> None:
    existing = ExistingItems(controlled_vocabularies=frozenset({"colours"}), node_names=frozenset({"red"}))
    project_input = ProjectInput(shortcode="0854", controlled_vocabularies=(_vocabulary("colours", "red"),))
    assert check_complete_input(project_input, existing=existing) == ()


MEMBERSHIP = memberships.membership(username="jdoe", role=ProjectRole.WRITE, groups=("editors",))


def test_membership_references_resolve_in_the_input() -> None:
    jdoe = users.user(username="jdoe", email="jdoe@example.org", given_name="J", family_name="D", password="p")
    project_input = ProjectInput(
        shortcode="0854",
        groups=(groups.group(name="editors", descriptions=EDITORS),),
        users=(jdoe,),
        memberships=(MEMBERSHIP,),
    )
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def test_membership_references_resolve_on_the_server() -> None:
    existing = ExistingItems(groups=frozenset({"editors"}), usernames=frozenset({"jdoe"}))
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP,))
    assert check_complete_input(project_input, existing=existing) == ()


def test_membership_references_do_not_resolve() -> None:
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP,))
    result = check_complete_input(project_input, existing=ExistingItems())
    context = MembershipContext(shortcode="0854", username="jdoe")
    assert result == (_unresolved("jdoe", context), _unresolved("editors", context))


def _circular(item: ClassName | PropertyName, super_name: ClassName | PropertyName) -> ProblemDetails:
    return ProblemDetails(detail=CircularInheritance(super_name=super_name), context=item)


def test_circular_inheritance_of_classes() -> None:
    a = classes.plain(data_model="biblio", name="A", labels=LABELS, project_super_classes=[BIBLIO.cls("B")])
    b = classes.plain(data_model="biblio", name="B", labels=LABELS, project_super_classes=[BIBLIO.cls("A")])
    c = classes.plain(data_model="biblio", name="C", labels=LABELS, project_super_classes=[BIBLIO.cls("A")])
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(a, b, c))
    assert check_complete_input(project_input, existing=ExistingItems()) == (
        _circular(a.name, b.name),
        _circular(b.name, a.name),
    )


def test_a_class_that_inherits_from_itself() -> None:
    a = classes.plain(data_model="biblio", name="A", labels=LABELS, project_super_classes=[BIBLIO.cls("A")])
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(a,))
    assert check_complete_input(project_input, existing=ExistingItems()) == (_circular(a.name, a.name),)


def test_circular_inheritance_of_properties() -> None:
    p = properties.text_one_line(
        data_model="biblio", name="p", labels=LABELS, project_super_properties=[BIBLIO.prop("q")]
    )
    q = properties.text_one_line(
        data_model="biblio", name="q", labels=LABELS, project_super_properties=[BIBLIO.prop("p")]
    )
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), properties=(p, q))
    assert check_complete_input(project_input, existing=ExistingItems()) == (
        _circular(p.name, q.name),
        _circular(q.name, p.name),
    )


def test_inheritance_from_a_class_on_the_server_is_not_circular() -> None:
    a = classes.plain(data_model="biblio", name="A", labels=LABELS, project_super_classes=[BIBLIO.cls("Base")])
    existing = ExistingItems(data_models=frozenset({"biblio"}), plain_classes=frozenset({BIBLIO.cls("Base")}))
    project_input = ProjectInput(shortcode="0854", classes=(a,))
    assert check_complete_input(project_input, existing=existing) == ()


POSITION = properties.seqnum(data_model="biblio", name="position", labels=LABELS)
IS_PART_OF_BOOK = properties.is_part_of(data_model="biblio", name="isPartOfBook", labels=LABELS)


def _page(name: str = "Page", **part_of_fields: object) -> ImageClass:
    part_of = classes.part_of(target=BIBLIO.cls("Book"), **part_of_fields)  # type: ignore[arg-type]
    return classes.image(data_model="biblio", name=name, labels=LABELS, part_of=part_of)


class TestPartOfProperties:
    def test_two_parts_can_share_the_same_part_properties(self) -> None:
        pages = (
            _page("Page", is_part_of=IS_PART_OF_BOOK, seqnum=POSITION),
            _page("Plate", is_part_of=IS_PART_OF_BOOK, seqnum=POSITION),
        )
        project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, *pages))
        assert check_complete_input(project_input, existing=ExistingItems()) == ()

    def test_a_part_property_with_the_name_of_an_input_property_is_a_duplicate(self) -> None:
        title = properties.seqnum(data_model="biblio", name="title", labels=LABELS)
        project_input = ProjectInput(
            shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, _page(seqnum=title)), properties=(TITLE,)
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (ProblemDetails(detail=DuplicateName(name="biblio:title"), context=BIBLIO.prop("title")),)

    def test_two_definitions_with_one_name_are_a_duplicate(self) -> None:
        other = properties.seqnum(data_model="biblio", name="position", labels=Labels(en="Other"))
        pages = (_page("Page", seqnum=POSITION), _page("Plate", seqnum=other))
        project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, *pages))
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (
            ProblemDetails(detail=DuplicateName(name="biblio:position"), context=BIBLIO.prop("position")),
        )

    def test_the_data_model_of_a_part_property_must_resolve(self) -> None:
        position = properties.seqnum(data_model="atlas", name="position", labels=LABELS)
        project_input = ProjectInput(
            shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, _page(seqnum=position))
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (_unresolved("atlas", names("atlas").prop("position")),)

    def test_a_class_may_not_name_a_part_property_in_its_cardinalities(self) -> None:
        letter = classes.plain(
            data_model="biblio", name="Letter", labels=LABELS, cardinalities=(cardinalities.zero_or_one(POSITION.name),)
        )
        project_input = ProjectInput(
            shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, _page(seqnum=POSITION), letter)
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (
            ProblemDetails(
                detail=PartOfPropertyInCardinalities(property="biblio:position"), context=BIBLIO.cls("Letter")
            ),
        )

    def test_one_is_part_of_property_has_one_target(self) -> None:
        atlas = classes.plain(data_model="biblio", name="Atlas", labels=LABELS)
        map_ = classes.image(
            data_model="biblio",
            name="Map",
            labels=LABELS,
            part_of=classes.part_of(target=atlas.name, is_part_of=IS_PART_OF_BOOK),
        )
        project_input = ProjectInput(
            shortcode="0854",
            data_models=(DATA_MODEL,),
            classes=(BOOK, atlas, _page(is_part_of=IS_PART_OF_BOOK), map_),
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        detail = IsPartOfWithSeveralTargets(property="biblio:isPartOfBook", targets="biblio:Book, biblio:Atlas")
        assert result == (ProblemDetails(detail=detail, context=IS_PART_OF_BOOK.name),)
