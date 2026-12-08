import pytest

from dsp_vre.complete_input import check_complete_input
from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import Context
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problems import ProblemDetails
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
