import json

from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import DuplicateCardinality
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import FileVisibilityInPrivateProject
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Language
from dsp_vre.permissions.models.visibility import FileVisibility


def test_context_to_json_has_sorted_keys() -> None:
    context = ClassName(data_model="biblio", name="Book")
    assert context.to_json() == '{"data_model": "biblio", "name": "Book"}'


def test_class_name_to_string_is_the_prefixed_name() -> None:
    assert ClassName(data_model="biblio", name="Book").to_string() == "biblio:Book"


def test_property_name_to_string_is_the_prefixed_name() -> None:
    assert PropertyName(data_model="biblio", name="author").to_string() == "biblio:author"


def test_detail_to_json_has_the_type_and_the_values() -> None:
    detail = EmptyText(field="labels", language=Language.DE)
    assert detail.to_json() == '{"field": "labels", "language": "DE", "type": "EmptyText"}'


def test_problem_to_string_without_context() -> None:
    problem = ProblemDetails(detail=MissingLanguage(field="labels"))
    assert problem.to_string() == "The labels have no language."


def test_problem_to_string_with_context() -> None:
    problem = ProblemDetails(
        detail=FileVisibilityInPrivateProject(file_visibility=FileVisibility.PUBLIC),
        context=ClassName(data_model="biblio", name="Page"),
    )
    expected = "biblio:Page: The file visibility is PUBLIC, but the project is private."
    assert problem.to_string() == expected


def test_problem_to_json_without_context() -> None:
    problem = ProblemDetails(detail=MissingLanguage(field="labels"))
    assert json.loads(problem.to_json()) == {
        "detail": {"type": "MissingLanguage", "field": "labels"},
        "context": None,
    }


def test_problem_to_json_with_context() -> None:
    problem = ProblemDetails(
        detail=FileVisibilityInPrivateProject(file_visibility=FileVisibility.PUBLIC),
        context=ClassName(data_model="biblio", name="Page"),
    )
    assert problem.to_json() == (
        '{"context": {"data_model": "biblio", "name": "Page"}, '
        '"detail": {"file_visibility": "PUBLIC", "type": "FileVisibilityInPrivateProject"}}'
    )


def test_cardinality_problem_has_the_class_as_context_and_the_property_in_the_detail() -> None:
    problem = ProblemDetails(
        detail=DuplicateCardinality(property_name=PropertyName(data_model="biblio", name="title")),
        context=ClassName(data_model="biblio", name="Book"),
    )
    expected = "biblio:Book: The property biblio:title has more than one cardinality on the class."
    assert problem.to_string() == expected


def test_membership_context_has_the_shortcode_and_the_username() -> None:
    context = MembershipContext(shortcode="0854", username="jdoe")
    assert context.to_string() == "shortcode='0854', username='jdoe'"
