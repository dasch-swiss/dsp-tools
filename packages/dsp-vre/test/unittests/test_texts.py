import pytest

from dsp_vre import texts
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Comment
from dsp_vre.models.texts import Description
from dsp_vre.models.texts import Label
from dsp_vre.models.texts import Language
from dsp_vre.models.texts import validate_label_and_comment


def test_labels_with_one_language_are_valid() -> None:
    assert Label(en="Book").validate() == ()


def test_labels_without_language() -> None:
    assert Label().validate() == (ProblemDetails(detail=MissingLanguage(field="label")),)


@pytest.mark.parametrize("text", ["", "  "])
def test_labels_with_empty_text(text: str) -> None:
    expected = (ProblemDetails(detail=EmptyText(field="label", language=Language.DE)),)
    assert Label(en="Book", de=text).validate() == expected


def test_labels_problems_get_parent_as_context() -> None:
    parent = DataModelContext(data_model="biblio")
    assert Label().validate(parent) == (ProblemDetails(detail=MissingLanguage(field="label"), context=parent),)


def test_labels_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="en expects"):
        Label(en=1)  # type: ignore[arg-type]


def test_comments_without_language() -> None:
    assert Comment().validate() == (ProblemDetails(detail=MissingLanguage(field="comment")),)


def test_comments_with_empty_text() -> None:
    expected = (ProblemDetails(detail=EmptyText(field="comment", language=Language.FR)),)
    assert Comment(fr="").validate() == expected


def test_validate_labels_and_comments_without_comments() -> None:
    context = DataModelContext(data_model="biblio")
    expected = (ProblemDetails(detail=MissingLanguage(field="label"), context=context),)
    assert validate_label_and_comment(Label(), None, context) == expected


def test_validate_labels_and_comments_collects_both() -> None:
    context = DataModelContext(data_model="biblio")
    expected = (
        ProblemDetails(detail=MissingLanguage(field="label"), context=context),
        ProblemDetails(detail=EmptyText(field="comment", language=Language.EN), context=context),
    )
    assert validate_label_and_comment(Label(), Comment(en=" "), context) == expected


def test_descriptions_without_language() -> None:
    assert Description().validate() == (ProblemDetails(detail=MissingLanguage(field="description")),)


def test_descriptions_with_empty_text() -> None:
    expected = (ProblemDetails(detail=EmptyText(field="description", language=Language.IT)),)
    assert Description(en="A project", it=" ").validate() == expected


def test_descriptions_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match="rm expects"):
        Description(rm=1)  # type: ignore[arg-type]


def test_labels_factory() -> None:
    assert texts.label(en="Book", de="Buch") == Label(en="Book", de="Buch")


def test_comments_factory() -> None:
    assert texts.comment(fr="Livre") == Comment(fr="Livre")


def test_descriptions_factory() -> None:
    assert texts.description(rm="Cudesch") == Description(rm="Cudesch")
