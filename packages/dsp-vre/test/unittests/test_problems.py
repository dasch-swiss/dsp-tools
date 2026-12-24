from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_permissions import FileVisibility
from dsp_vre.vre_results import CardinalityContext
from dsp_vre.vre_results import CircularInheritance
from dsp_vre.vre_results import DuplicateCardinality
from dsp_vre.vre_results import EmptyText
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import FileVisibilityContext
from dsp_vre.vre_results import FileVisibilityOnPrivateClass
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import InvalidRestrictedView
from dsp_vre.vre_results import MembershipContext
from dsp_vre.vre_results import MissingLanguage
from dsp_vre.vre_results import NotSupportedYet
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectAdminContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import ProjectNotFound
from dsp_vre.vre_results import VisibilityContext
from dsp_vre.vre_texts import Language


def test_context_to_dict() -> None:
    context = ClassName(data_model="biblio", name="Book")
    assert context.to_dict() == {"data_model": "biblio", "name": "Book"}


def test_class_name_to_string_is_the_prefixed_name() -> None:
    assert ClassName(data_model="biblio", name="Book").to_string() == "biblio:Book"


def test_property_name_to_string_is_the_prefixed_name() -> None:
    assert PropertyName(data_model="biblio", name="author").to_string() == "biblio:author"


def test_detail_to_dict_has_the_type_and_the_values() -> None:
    detail = EmptyText(field="label", language=Language.DE)
    assert detail.to_dict() == {"field": "label", "language": "DE", "type": "EmptyText"}


def test_empty_text_message() -> None:
    assert EmptyText(field="label", language=Language.DE).to_string() == "The label is empty in the language DE."


def test_detail_to_dict_keeps_an_int() -> None:
    assert InvalidRestrictedView(value=100).to_dict() == {"value": 100, "type": "InvalidRestrictedView"}


def test_detail_to_dict_nests_a_name() -> None:
    detail = DuplicateCardinality(property_name=PropertyName(data_model="biblio", name="title"))
    expected = {"property_name": {"data_model": "biblio", "name": "title"}, "type": "DuplicateCardinality"}
    assert detail.to_dict() == expected


def test_problem_to_string_without_context() -> None:
    problem = ProblemDetails(detail=MissingLanguage(field="label"))
    assert problem.to_string() == "The label has no language."


def test_problem_to_string_with_context() -> None:
    problem = ProblemDetails(
        detail=FileVisibilityOnPrivateClass(file_visibility=FileVisibility.PUBLIC),
        context=ClassName(data_model="biblio", name="Page"),
    )
    expected = "biblio:Page: The class is private, thus it cannot have the file visibility PUBLIC."
    assert problem.to_string() == expected


def test_problem_to_dict_without_context() -> None:
    problem = ProblemDetails(detail=MissingLanguage(field="label"))
    assert problem.to_dict() == {
        "detail": {"type": "MissingLanguage", "field": "label"},
        "context": None,
    }


def test_problem_to_dict_with_context() -> None:
    problem = ProblemDetails(
        detail=FileVisibilityOnPrivateClass(file_visibility=FileVisibility.PUBLIC),
        context=ClassName(data_model="biblio", name="Page"),
    )
    assert problem.to_dict() == {
        "context": {"data_model": "biblio", "name": "Page"},
        "detail": {"file_visibility": "PUBLIC", "type": "FileVisibilityOnPrivateClass"},
    }


def test_cardinality_problem_has_the_class_as_context_and_the_property_in_the_detail() -> None:
    problem = ProblemDetails(
        detail=DuplicateCardinality(property_name=PropertyName(data_model="biblio", name="title")),
        context=ClassName(data_model="biblio", name="Book"),
    )
    expected = "biblio:Book: The property biblio:title has more than one cardinality on the class."
    assert problem.to_string() == expected


def test_the_context_of_a_project_admin_differs_from_the_membership() -> None:
    context = ProjectAdminContext(shortcode="0854", username="jdoe")
    assert context.to_string() == "project admin, shortcode='0854', username='jdoe'"


def test_the_contexts_of_the_parts_of_a_class() -> None:
    book, title = ClassName(data_model="biblio", name="Book"), PropertyName(data_model="biblio", name="title")
    cardinality = CardinalityContext(class_name=book, property_name=title)
    assert cardinality.to_string() == "biblio:Book / biblio:title"
    assert cardinality.to_dict() == {"class_name": book.to_dict(), "property_name": title.to_dict()}
    assert VisibilityContext(item=title).to_string() == "visibility of biblio:title"
    assert FileVisibilityContext(class_name=book).to_string() == "visibility of the files of biblio:Book"


def test_membership_context_has_the_shortcode_and_the_username() -> None:
    context = MembershipContext(shortcode="0854", username="jdoe")
    assert context.to_string() == "shortcode='0854', username='jdoe'"


def test_invalid_format_to_string() -> None:
    assert InvalidFormat(field="name", value="1a").to_string() == "The name '1a' has an invalid format."


def test_empty_value_to_string() -> None:
    assert EmptyValue(field="label").to_string() == "The label is empty."


def test_not_found_names_the_missing_item() -> None:
    problem = ProblemDetails(detail=ProjectNotFound(), context=ProjectContext(shortcode="0854"))
    assert problem.to_string() == "shortcode='0854': The item does not exist on the server."
    assert problem.to_dict() == {"detail": {"type": "ProjectNotFound"}, "context": {"shortcode": "0854"}}


def test_not_supported_yet_names_the_feature() -> None:
    problem = ProblemDetails(detail=NotSupportedYet(feature="part_of"), context=ClassName(data_model="b", name="Page"))
    assert problem.to_string() == "b:Page: dsp-vre does not support part_of yet."
    assert problem.to_dict()["detail"] == {"feature": "part_of", "type": "NotSupportedYet"}


def test_circular_inheritance_names_the_super() -> None:
    detail = CircularInheritance(super_name=ClassName(data_model="b", name="A"))
    problem = ProblemDetails(detail=detail, context=ClassName(data_model="b", name="B"))
    assert problem.to_string() == "b:B: The inheritance from b:A is circular."
    assert problem.to_dict()["detail"] == {
        "super_name": {"data_model": "b", "name": "A"},
        "type": "CircularInheritance",
    }
