import pytest

from dsp_vre.complete_input import check_complete_input
from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import compound_objects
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
from dsp_vre.models.problem_types import UserMismatch
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ControlledVocabularyRef
from dsp_vre.models.texts import Comment
from dsp_vre.models.texts import Description
from dsp_vre.models.texts import Label
from dsp_vre.names import names
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User
from dsp_vre.permissions.models.users import UserAccount
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

EDITORS = Description(en="Editors")


def test_project_input_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)shortcode expects.*classes expects.*memberships expects"):
        ProjectInput(shortcode=1, classes=["Book"], memberships=("jdoe",))  # type: ignore[arg-type]


def test_existing_items_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)data_models expects.*plain_classes expects"):
        ExistingItems(data_models={"biblio"}, plain_classes=frozenset({"biblio:Book"}))  # type: ignore[arg-type]


BIBLIO = names("biblio")
LABEL = Label(en="Label")
DATA_MODEL = data_models.data_model(BIBLIO, label="Bibliography")
TITLE = properties.text_one_line(BIBLIO.prop("title"), label=LABEL)
BOOK = classes.plain(BIBLIO.cls("Book"), label=LABEL)


def _unresolved(target: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=UnresolvedReference(target=target), context=context)


def test_valid_input_has_no_problems() -> None:
    page = classes.image(
        BIBLIO.cls("Page"),
        label=LABEL,
        project_super_classes=(BIBLIO.cls("Book"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=compound_objects.part_of(target=BIBLIO.cls("Book")),
    )
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, page), properties=(TITLE,))
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def test_class_references_resolve_on_the_server() -> None:
    page = classes.image(
        BIBLIO.cls("Page"),
        label=LABEL,
        project_super_classes=(BIBLIO.cls("Book"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=compound_objects.part_of(target=BIBLIO.cls("Book")),
    )
    existing = ExistingItems(
        data_models=frozenset({"biblio"}),
        plain_classes=frozenset({BIBLIO.cls("Book")}),
        properties=frozenset({BIBLIO.prop("title")}),
    )
    assert check_complete_input(ProjectInput(shortcode="0854", classes=(page,)), existing=existing) == ()


def test_class_references_do_not_resolve() -> None:
    page = classes.image(
        BIBLIO.cls("Page"),
        label=LABEL,
        project_super_classes=(BIBLIO.cls("Document"),),
        cardinalities=(cardinalities.one(BIBLIO.prop("title")),),
        part_of=compound_objects.part_of(target=BIBLIO.cls("Book")),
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
        BIBLIO.prop("hasAuthor"),
        label=LABEL,
        subject_class=BIBLIO.cls("Book"),
        project_super_properties=(BIBLIO.prop("title"),),
        target_restriction=BIBLIO.cls("Person"),
    )
    genre = properties.controlled_vocabulary(
        BIBLIO.prop("hasGenre"),
        label=LABEL,
        controlled_vocabulary=ControlledVocabularyRef(name="genres"),
    )
    return link, genre


def test_property_references_resolve_in_the_input() -> None:
    person = classes.plain(BIBLIO.cls("Person"), label=LABEL)
    genres = controlled_vocabularies.controlled_vocabulary(
        name="genres", label=LABEL, comment=Comment(en="Genres"), nodes=()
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
    return classes.image(BIBLIO.cls("Page"), label=LABEL, part_of=compound_objects.part_of(target=BIBLIO.cls("Photo")))


def _link_to_book() -> LinkToClassWithFileProperty:
    return properties.link_to_class_with_file(
        BIBLIO.prop("hasScan"), label=LABEL, target_restriction=BIBLIO.cls("Book")
    )


def test_part_of_target_with_file_in_the_input() -> None:
    photo = classes.image(BIBLIO.cls("Photo"), label=LABEL)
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
    return classes.image(BIBLIO.cls("Photo"), label=LABEL, file_visibility=file_visibility)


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
    nodes = [controlled_vocabularies.node(name=node, label=LABEL) for node in node_names]
    return controlled_vocabularies.controlled_vocabulary(
        name=name, label=LABEL, comment=Comment(en="Comment"), nodes=nodes
    )


def _duplicate(name: str, context: Context) -> ProblemDetails:
    return ProblemDetails(detail=DuplicateName(name=name), context=context)


def test_duplicate_item_names() -> None:
    jdoe = users.user(username="jdoe", email="jdoe@example.org", given_name="J", family_name="D", password="p")
    editors = groups.group(name="editors", description=EDITORS)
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


MEMBERSHIP = memberships.membership(
    user=users.user_account(username="jdoe", email="jdoe@example.com"),
    role=ProjectRole.WRITE,
    groups=("editors",),
)
MEMBERSHIP_WITHOUT_GROUPS = memberships.membership(
    user=users.user_account(username="jdoe", email="jdoe@example.com"), role=ProjectRole.WRITE
)
JDOE_ACCOUNT = UserAccount(username="jdoe", email="jdoe@example.com")


def test_membership_references_resolve_in_the_input() -> None:
    project_input = ProjectInput(
        shortcode="0854",
        groups=(groups.group(name="editors", description=EDITORS),),
        users=(_user("jdoe", "jdoe@example.com"),),
        memberships=(MEMBERSHIP,),
    )
    assert check_complete_input(project_input, existing=ExistingItems()) == ()


def test_membership_references_resolve_on_the_server() -> None:
    existing = ExistingItems(groups=frozenset({"editors"}), users=frozenset({JDOE_ACCOUNT}))
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP,))
    assert check_complete_input(project_input, existing=existing) == ()


def _user(username: str, email: str) -> User:
    return users.user(username=username, email=email, given_name="J", family_name="D", password="p")


def _mismatch(username: str, email: str) -> ProblemDetails:
    context = MembershipContext(shortcode="0854", username=username)
    return ProblemDetails(detail=UserMismatch(username=username, email=email), context=context)


def test_membership_of_an_input_user_with_another_email_is_a_mismatch() -> None:
    project_input = ProjectInput(
        shortcode="0854", users=(_user("jdoe", "other@example.com"),), memberships=(MEMBERSHIP_WITHOUT_GROUPS,)
    )
    result = check_complete_input(project_input, existing=ExistingItems())
    assert result == (_mismatch("jdoe", "jdoe@example.com"),)


def test_membership_of_a_server_user_with_another_email_is_a_mismatch() -> None:
    existing = ExistingItems(users=frozenset({UserAccount(username="jdoe", email="other@example.com")}))
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP_WITHOUT_GROUPS,))
    assert check_complete_input(project_input, existing=existing) == (_mismatch("jdoe", "jdoe@example.com"),)


def test_membership_of_a_server_user_with_another_username_is_a_mismatch() -> None:
    existing = ExistingItems(users=frozenset({UserAccount(username="other", email="jdoe@example.com")}))
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP_WITHOUT_GROUPS,))
    assert check_complete_input(project_input, existing=existing) == (_mismatch("jdoe", "jdoe@example.com"),)


def test_the_server_user_wins_over_an_input_user_with_the_same_username() -> None:
    """The input user is not created, thus the membership goes to the server user."""
    existing = ExistingItems(users=frozenset({UserAccount(username="jdoe", email="other@example.com")}))
    project_input = ProjectInput(
        shortcode="0854", users=(_user("jdoe", "jdoe@example.com"),), memberships=(MEMBERSHIP_WITHOUT_GROUPS,)
    )
    assert check_complete_input(project_input, existing=existing) == (_mismatch("jdoe", "jdoe@example.com"),)


def test_the_server_user_wins_over_an_input_user_with_the_same_email() -> None:
    """The input user is not created, thus no user has the username of the membership."""
    existing = ExistingItems(users=frozenset({UserAccount(username="other", email="jdoe@example.com")}))
    project_input = ProjectInput(
        shortcode="0854", users=(_user("jdoe", "jdoe@example.com"),), memberships=(MEMBERSHIP_WITHOUT_GROUPS,)
    )
    assert check_complete_input(project_input, existing=existing) == (_mismatch("jdoe", "jdoe@example.com"),)


def test_membership_references_do_not_resolve() -> None:
    project_input = ProjectInput(shortcode="0854", memberships=(MEMBERSHIP,))
    result = check_complete_input(project_input, existing=ExistingItems())
    context = MembershipContext(shortcode="0854", username="jdoe")
    assert result == (_unresolved("jdoe", context), _unresolved("editors", context))


def _circular(item: ClassName | PropertyName, super_name: ClassName | PropertyName) -> ProblemDetails:
    return ProblemDetails(detail=CircularInheritance(super_name=super_name), context=item)


def test_circular_inheritance_of_classes() -> None:
    a = classes.plain(BIBLIO.cls("A"), label=LABEL, project_super_classes=[BIBLIO.cls("B")])
    b = classes.plain(BIBLIO.cls("B"), label=LABEL, project_super_classes=[BIBLIO.cls("A")])
    c = classes.plain(BIBLIO.cls("C"), label=LABEL, project_super_classes=[BIBLIO.cls("A")])
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(a, b, c))
    assert check_complete_input(project_input, existing=ExistingItems()) == (
        _circular(a.name, b.name),
        _circular(b.name, a.name),
    )


def test_a_class_that_inherits_from_itself() -> None:
    a = classes.plain(BIBLIO.cls("A"), label=LABEL, project_super_classes=[BIBLIO.cls("A")])
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(a,))
    assert check_complete_input(project_input, existing=ExistingItems()) == (_circular(a.name, a.name),)


def test_circular_inheritance_of_properties() -> None:
    p = properties.text_one_line(BIBLIO.prop("p"), label=LABEL, project_super_properties=[BIBLIO.prop("q")])
    q = properties.text_one_line(BIBLIO.prop("q"), label=LABEL, project_super_properties=[BIBLIO.prop("p")])
    project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), properties=(p, q))
    assert check_complete_input(project_input, existing=ExistingItems()) == (
        _circular(p.name, q.name),
        _circular(q.name, p.name),
    )


def test_inheritance_from_a_class_on_the_server_is_not_circular() -> None:
    a = classes.plain(BIBLIO.cls("A"), label=LABEL, project_super_classes=[BIBLIO.cls("Base")])
    existing = ExistingItems(data_models=frozenset({"biblio"}), plain_classes=frozenset({BIBLIO.cls("Base")}))
    project_input = ProjectInput(shortcode="0854", classes=(a,))
    assert check_complete_input(project_input, existing=existing) == ()


POSITION = compound_objects.seqnum(BIBLIO.prop("position"), label=LABEL)
IS_PART_OF_BOOK = compound_objects.is_part_of(BIBLIO.prop("isPartOfBook"), label=LABEL)


def _page(name: str = "Page", **part_of_fields: object) -> ImageClass:
    part_of = compound_objects.part_of(target=BIBLIO.cls("Book"), **part_of_fields)  # type: ignore[arg-type]
    return classes.image(BIBLIO.cls(name), label=LABEL, part_of=part_of)


class TestPartOfProperties:
    def test_two_parts_can_share_the_same_part_properties(self) -> None:
        pages = (
            _page("Page", is_part_of=IS_PART_OF_BOOK, seqnum=POSITION),
            _page("Plate", is_part_of=IS_PART_OF_BOOK, seqnum=POSITION),
        )
        project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, *pages))
        assert check_complete_input(project_input, existing=ExistingItems()) == ()

    def test_a_part_property_with_the_name_of_an_input_property_is_a_duplicate(self) -> None:
        title = compound_objects.seqnum(BIBLIO.prop("title"), label=LABEL)
        project_input = ProjectInput(
            shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, _page(seqnum=title)), properties=(TITLE,)
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (ProblemDetails(detail=DuplicateName(name="biblio:title"), context=BIBLIO.prop("title")),)

    def test_two_definitions_with_one_name_are_a_duplicate(self) -> None:
        other = compound_objects.seqnum(BIBLIO.prop("position"), label=Label(en="Other"))
        pages = (_page("Page", seqnum=POSITION), _page("Plate", seqnum=other))
        project_input = ProjectInput(shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, *pages))
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (
            ProblemDetails(detail=DuplicateName(name="biblio:position"), context=BIBLIO.prop("position")),
        )

    def test_the_data_model_of_a_part_property_must_resolve(self) -> None:
        position = compound_objects.seqnum(names("atlas").prop("position"), label=LABEL)
        project_input = ProjectInput(
            shortcode="0854", data_models=(DATA_MODEL,), classes=(BOOK, _page(seqnum=position))
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        assert result == (_unresolved("atlas", names("atlas").prop("position")),)

    def test_a_class_may_not_name_a_part_property_in_its_cardinalities(self) -> None:
        letter = classes.plain(
            BIBLIO.cls("Letter"), label=LABEL, cardinalities=(cardinalities.zero_or_one(POSITION.name),)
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
        atlas = classes.plain(BIBLIO.cls("Atlas"), label=LABEL)
        map_ = classes.image(
            BIBLIO.cls("Map"),
            label=LABEL,
            part_of=compound_objects.part_of(target=atlas.name, is_part_of=IS_PART_OF_BOOK),
        )
        project_input = ProjectInput(
            shortcode="0854",
            data_models=(DATA_MODEL,),
            classes=(BOOK, atlas, _page(is_part_of=IS_PART_OF_BOOK), map_),
        )
        result = check_complete_input(project_input, existing=ExistingItems())
        detail = IsPartOfWithSeveralTargets(property="biblio:isPartOfBook", targets="biblio:Book, biblio:Atlas")
        assert result == (ProblemDetails(detail=detail, context=IS_PART_OF_BOOK.name),)
