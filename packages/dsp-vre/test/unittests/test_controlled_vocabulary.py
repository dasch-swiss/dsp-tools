import pytest

from dsp_vre.controlled_vocabularies import controlled_vocabularies
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.contexts import NodeContext
from dsp_vre.models.problem_types import DuplicateName
from dsp_vre.models.problem_types import EmptyText
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.models.texts import Language

CONTEXT = ControlledVocabularyContext(controlled_vocabulary="colours")


def _node(name: str, *nodes: ControlledVocabularyNode) -> ControlledVocabularyNode:
    return ControlledVocabularyNode(name=name, labels=Labels(en=name), nodes=nodes)


def _vocabulary(*nodes: ControlledVocabularyNode) -> ControlledVocabulary:
    return ControlledVocabulary(
        name="colours", labels=Labels(en="Colours"), comments=Comments(en="Colours"), nodes=nodes
    )


def test_node_factory_converts_sequences() -> None:
    result = controlled_vocabularies.node(name="warm", labels=Labels(en="Warm"), nodes=[_node("red")])
    assert result == ControlledVocabularyNode(name="warm", labels=Labels(en="Warm"), nodes=(_node("red"),))


def test_vocabulary_factory_converts_sequences() -> None:
    result = controlled_vocabularies.controlled_vocabulary(
        name="colours", labels=Labels(en="Colours"), comments=Comments(en="Colours"), nodes=[_node("red")]
    )
    assert result == _vocabulary(_node("red"))


def test_node_wrong_type_of_sub_node_raises() -> None:
    with pytest.raises(TypeError, match="nodes expects a tuple of ControlledVocabularyNode"):
        ControlledVocabularyNode(name="warm", labels=Labels(en="Warm"), nodes=("red",))  # type: ignore[arg-type]


def test_vocabulary_wrong_type_raises() -> None:
    with pytest.raises(TypeError, match=r"(?s)comments expects.*nodes expects"):
        ControlledVocabulary(name="colours", labels=Labels(en="Colours"), comments=None, nodes=[])  # type: ignore[arg-type]


def test_node_as_context() -> None:
    assert _node("red").as_context() == NodeContext(node="red")


def test_vocabulary_as_context() -> None:
    assert _vocabulary().as_context() == CONTEXT


def test_valid_tree_of_three_levels_has_no_problems() -> None:
    vocabulary = _vocabulary(_node("warm", _node("red", _node("crimson"), _node("scarlet")), _node("orange")))
    assert vocabulary.validate() == ()


def test_node_problems_of_all_levels() -> None:
    crimson = ControlledVocabularyNode(name="crimson", labels=Labels(), comments=Comments(fr=""))
    node = _node("warm", _node("red", crimson))
    expected = (
        ProblemDetails(detail=MissingLanguage(field="labels"), context=NodeContext(node="crimson")),
        ProblemDetails(detail=EmptyText(field="comments", language=Language.FR), context=NodeContext(node="crimson")),
    )
    assert node.validate() == expected


def test_node_with_empty_name() -> None:
    node = ControlledVocabularyNode(name=" ", labels=Labels(en="Red"))
    assert node.validate() == (ProblemDetails(detail=EmptyValue(field="name"), context=NodeContext(node=" ")),)


def test_vocabulary_own_problems() -> None:
    vocabulary = ControlledVocabulary(name="colours", labels=Labels(), comments=Comments(), nodes=())
    expected = (
        ProblemDetails(detail=MissingLanguage(field="labels"), context=CONTEXT),
        ProblemDetails(detail=MissingLanguage(field="comments"), context=CONTEXT),
    )
    assert vocabulary.validate() == expected


def test_vocabulary_collects_node_problems() -> None:
    red = ControlledVocabularyNode(name="red", labels=Labels())
    vocabulary = _vocabulary(_node("warm", red))
    assert vocabulary.validate() == (
        ProblemDetails(detail=MissingLanguage(field="labels"), context=NodeContext(node="red")),
    )


def test_duplicate_node_names_in_the_tree() -> None:
    vocabulary = _vocabulary(_node("warm", _node("red")), _node("cold", _node("red"), _node("red")))
    assert vocabulary.validate() == (ProblemDetails(detail=DuplicateName(name="red"), context=CONTEXT),)


def test_vocabulary_node_names_of_all_levels() -> None:
    vocabulary = _vocabulary(_node("warm", _node("red", _node("crimson"))), _node("cold"))
    assert vocabulary.node_names() == frozenset({"warm", "red", "crimson", "cold"})
