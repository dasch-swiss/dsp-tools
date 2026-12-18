from dsp_vre._create.validation import controlled_vocabulary_input_problems
from dsp_vre._create.validation import data_model_input_problems
from dsp_vre._create.validation import group_input_problems
from dsp_vre._data_model import classes
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import GroupContext
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problem_types import InvalidFormat
from dsp_vre._models.problem_types import MissingLanguage
from dsp_vre._models.problem_types import NotSupportedYet
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label
from dsp_vre._names import names
from dsp_vre._permissions.groups import group
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre.vre_controlled_vocabularies import ControlledVocabulary
from dsp_vre.vre_controlled_vocabularies import controlled_vocabulary
from dsp_vre.vre_controlled_vocabularies import node

BOOK = classes.plain_class(names("biblio").cls("Book"), label=Label(en="Book"))
EDITORS = group(name="editors", description=Description(en="Editors"))


def _vocabulary(name: str, *node_names: str) -> ControlledVocabulary:
    nodes = [node(name=x, label=Label(en=x)) for x in node_names]
    return controlled_vocabulary(name=name, label=Label(en=name), comment=Comment(en="Comment"), nodes=nodes)


def _all_kinds_twice() -> ProjectInput:
    """An input with two items of each kind that share a name."""
    genres = _vocabulary("genres")
    return ProjectInput(
        shortcode="0854", classes=(BOOK, BOOK), groups=(EDITORS, EDITORS), controlled_vocabularies=(genres, genres)
    )


def test_data_model_input_without_problems() -> None:
    assert data_model_input_problems(ProjectInput(shortcode="0854"), ExistingItems()) == ()


def test_data_model_input_has_the_problems_of_an_item_across_items_and_of_unsupported_features() -> None:
    book = classes.plain_class(names("biblio").cls("Book"), label=Label())
    scan = classes.document_class(
        names("biblio").cls("Scan"), label=Label(en="Scan"), file_visibility=FileVisibility.PRIVATE
    )
    problems = data_model_input_problems(ProjectInput(shortcode="0854", classes=(book, scan)), ExistingItems())
    assert ProblemDetails(detail=MissingLanguage(field="label"), context=book.name) in problems
    assert ProblemDetails(detail=NotSupportedYet(feature="the file visibility PRIVATE"), context=scan.name) in problems


def test_data_model_input_ignores_the_other_kinds_of_items() -> None:
    existing = ExistingItems(data_models=frozenset({"biblio"}))
    problems = data_model_input_problems(_all_kinds_twice(), existing)
    assert problems == (ProblemDetails(detail=DuplicateName(name="biblio:Book"), context=BOOK.name),)


def test_group_input_has_the_problems_of_a_group() -> None:
    invalid = group(name="edi/tors", description=Description(en="Editors"))
    context = GroupContext(group="edi/tors")
    problems = group_input_problems(ProjectInput(shortcode="0854", groups=(invalid,)))
    assert problems == (ProblemDetails(detail=InvalidFormat(field="name", value="edi/tors"), context=context),)


def test_group_input_ignores_the_other_kinds_of_items() -> None:
    problems = group_input_problems(_all_kinds_twice())
    assert problems == (ProblemDetails(detail=DuplicateName(name="editors"), context=GroupContext(group="editors")),)


def test_controlled_vocabulary_input_has_the_duplicate_nodes_with_the_server() -> None:
    existing = ExistingItems(controlled_vocabularies=frozenset({"colours"}), node_names=frozenset({"red"}))
    project_input = ProjectInput(shortcode="0854", controlled_vocabularies=(_vocabulary("genres", "red"),))
    problems = controlled_vocabulary_input_problems(project_input, existing)
    assert problems == (ProblemDetails(detail=DuplicateName(name="red"), context=NodeContext(node="red")),)


def test_controlled_vocabulary_input_ignores_the_other_kinds_of_items() -> None:
    problems = controlled_vocabulary_input_problems(_all_kinds_twice(), ExistingItems())
    context = ControlledVocabularyContext(controlled_vocabulary="genres")
    assert problems == (ProblemDetails(detail=DuplicateName(name="genres"), context=context),)
