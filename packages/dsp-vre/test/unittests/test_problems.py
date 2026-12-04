import json

from dsp_vre.models.contexts import CardinalityContext
from dsp_vre.models.contexts import ClassContext
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import FileVisibilityInPrivateProject
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Language
from dsp_vre.permissions.models.visibility import FileVisibility


def test_context_to_json_has_sorted_keys() -> None:
    context = ClassContext(data_model="biblio", class_name="Book")
    assert context.to_json() == '{"class_name": "Book", "data_model": "biblio"}'


def test_context_to_json_keeps_a_parent_that_is_not_filled() -> None:
    assert json.loads(ClassContext(class_name="Book").to_json()) == {"class_name": "Book", "data_model": None}


def test_context_to_string_lists_the_parents_first() -> None:
    context = CardinalityContext(
        data_model="biblio", class_name="Book", property_data_model="biblio", property_name="author"
    )
    expected = "data_model='biblio', class_name='Book', property_data_model='biblio', property_name='author'"
    assert context.to_string() == expected


def test_context_to_string_leaves_out_a_parent_that_is_not_filled() -> None:
    assert ClassContext(class_name="Book").to_string() == "class_name='Book'"


def test_detail_to_json_has_the_type_and_the_values() -> None:
    detail = EmptyText(field="labels", language=Language.DE)
    assert detail.to_json() == '{"field": "labels", "language": "DE", "type": "EmptyText"}'


def test_problem_to_string_without_context() -> None:
    problem = ProblemDetails(detail=MissingLanguage(field="labels"))
    assert problem.to_string() == "The labels have no language."


def test_problem_to_string_with_context() -> None:
    problem = ProblemDetails(
        detail=FileVisibilityInPrivateProject(file_visibility=FileVisibility.PUBLIC),
        context=ClassContext(data_model="biblio", class_name="Page"),
    )
    expected = "data_model='biblio', class_name='Page': The file visibility is PUBLIC, but the project is private."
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
        context=ClassContext(data_model="biblio", class_name="Page"),
    )
    assert problem.to_json() == (
        '{"context": {"class_name": "Page", "data_model": "biblio"}, '
        '"detail": {"file_visibility": "PUBLIC", "type": "FileVisibilityInPrivateProject"}}'
    )
