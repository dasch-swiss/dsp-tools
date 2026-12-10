import pytest

from dsp_vre import texts
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import Language
from dsp_vre.models.texts import validate_labels_and_comments


def test_labels_with_one_language_are_valid() -> None:
    assert Labels(en="Book").validate() == ()


def test_labels_without_language() -> None:
    assert Labels().validate() == (ProblemDetails(detail=MissingLanguage(field="labels")),)


@pytest.mark.parametrize("text", ["", "  "])
def test_labels_with_empty_text(text: str) -> None:
    expected = (ProblemDetails(detail=EmptyText(field="labels", language=Language.DE)),)
    assert Labels(en="Book", de=text).validate() == expected


def test_labels_problems_get_parent_as_context() -> None:
    parent = DataModelContext(data_model="biblio")
    assert Labels().validate(parent) == (ProblemDetails(detail=MissingLanguage(field="labels"), context=parent),)


def test_labels_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="en expects"):
        Labels(en=1)  # type: ignore[arg-type]


def test_comments_without_language() -> None:
    assert Comments().validate() == (ProblemDetails(detail=MissingLanguage(field="comments")),)


def test_comments_with_empty_text() -> None:
    expected = (ProblemDetails(detail=EmptyText(field="comments", language=Language.FR)),)
    assert Comments(fr="").validate() == expected


def test_validate_labels_and_comments_without_comments() -> None:
    context = DataModelContext(data_model="biblio")
    expected = (ProblemDetails(detail=MissingLanguage(field="labels"), context=context),)
    assert validate_labels_and_comments(Labels(), None, context) == expected


def test_validate_labels_and_comments_collects_both() -> None:
    context = DataModelContext(data_model="biblio")
    expected = (
        ProblemDetails(detail=MissingLanguage(field="labels"), context=context),
        ProblemDetails(detail=EmptyText(field="comments", language=Language.EN), context=context),
    )
    assert validate_labels_and_comments(Labels(), Comments(en=" "), context) == expected


def test_descriptions_without_language() -> None:
    assert Descriptions().validate() == (ProblemDetails(detail=MissingLanguage(field="descriptions")),)


def test_descriptions_with_empty_text() -> None:
    expected = (ProblemDetails(detail=EmptyText(field="descriptions", language=Language.IT)),)
    assert Descriptions(en="A project", it=" ").validate() == expected


def test_descriptions_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="rm expects"):
        Descriptions(rm=1)  # type: ignore[arg-type]


def test_labels_factory() -> None:
    assert texts.labels(en="Book", de="Buch") == Labels(en="Book", de="Buch")


def test_comments_factory() -> None:
    assert texts.comments(fr="Livre") == Comments(fr="Livre")


def test_descriptions_factory() -> None:
    assert texts.descriptions(rm="Cudesch") == Descriptions(rm="Cudesch")
