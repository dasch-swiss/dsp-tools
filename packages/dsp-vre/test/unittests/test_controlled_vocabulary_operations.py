"""The operation that writes controlled vocabularies."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from typing import assert_type
from unittest.mock import Mock
from unittest.mock import call

import pytest

from dsp_vre._controlled_vocabularies import operations as operations_module
from dsp_vre._controlled_vocabularies import primitives as primitives_module
from dsp_vre._controlled_vocabularies.models.definitions import ControlledVocabularyDefinition
from dsp_vre._controlled_vocabularies.models.definitions import NodeDefinition
from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._controlled_vocabularies.models.handles import NodeHandle
from dsp_vre._controlled_vocabularies.models.handles import NodesOnServer
from dsp_vre._controlled_vocabularies.models.handles import Siblings
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_controlled_vocabularies import controlled_vocabulary
from dsp_vre.vre_controlled_vocabularies import create_or_skip_controlled_vocabularies
from dsp_vre.vre_controlled_vocabularies import node
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import ControlledVocabularyContext
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import DuplicateName
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import Entry
from dsp_vre.vre_results import Existing
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import InvalidInput
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NodeContext
from dsp_vre.vre_results import NotAttempted
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import OutcomeUnknown
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import Success
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import comment
from dsp_vre.vre_texts import label

if TYPE_CHECKING:
    from dsp_vre.vre_controlled_vocabularies import ControlledVocabulary
    from dsp_vre.vre_controlled_vocabularies import ControlledVocabularyNode
    from dsp_vre.vre_controlled_vocabularies import ControlledVocabularyProblem
    from dsp_vre.vre_results import Context
    from dsp_vre.vre_results import Progress
    from dsp_vre.vre_results import Result

SHORTCODE = "0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
PROJECT = ProjectContext(shortcode=SHORTCODE)
HANDLE = ProjectHandle(server=SESSION.server, shortcode=SHORTCODE, iri="project-iri")
DEFECT = ConnectionLostError("down")


def _node(name: str, *nodes: ControlledVocabularyNode) -> ControlledVocabularyNode:
    return node(name=name, label=label(en=name), nodes=nodes)


def _vocabulary(name: str, *nodes: ControlledVocabularyNode) -> ControlledVocabulary:
    return controlled_vocabulary(name=name, label=label(en=name), comment=comment(en=name), nodes=nodes)


COLOURS = _vocabulary("colours", _node("warm", _node("red", _node("crimson")), _node("orange")), _node("cold"))
SHAPES = _vocabulary("shapes", _node("round"))
COLOURS_CONTEXT = ControlledVocabularyContext(controlled_vocabulary="colours")
SHAPES_CONTEXT = ControlledVocabularyContext(controlled_vocabulary="shapes")
WARM, RED, CRIMSON, ORANGE, COLD, ROUND = (
    NodeContext(node=x) for x in ("warm", "red", "crimson", "orange", "cold", "round")
)
STEPS: list[tuple[Context, ControlledVocabularyContext]] = [
    (COLOURS_CONTEXT, COLOURS_CONTEXT),
    (WARM, COLOURS_CONTEXT),
    (RED, COLOURS_CONTEXT),
    (CRIMSON, COLOURS_CONTEXT),
    (ORANGE, COLOURS_CONTEXT),
    (COLD, COLOURS_CONTEXT),
    (SHAPES_CONTEXT, SHAPES_CONTEXT),
    (ROUND, SHAPES_CONTEXT),
]


def _name(context: Context) -> str:
    if isinstance(context, ControlledVocabularyContext):
        return context.controlled_vocabulary
    assert isinstance(context, NodeContext)
    return context.node


def _created(context: Context) -> Success[Created]:
    return Success(Created(context=context, iri=f"{_name(context)}-iri"))


def _existing(context: Context) -> Success[Existing]:
    return Success(Existing(context=context, iri=f"{_name(context)}-iri"))


def _blocked(context: Context, by: Context | None) -> Failure[NotAttempted]:
    return Failure(NotAttempted(context=context, blocked_by=by))


ALL_NODES_BLOCKED = (
    _blocked(WARM, COLOURS_CONTEXT),
    _blocked(RED, WARM),
    _blocked(CRIMSON, RED),
    _blocked(ORANGE, WARM),
    _blocked(COLD, COLOURS_CONTEXT),
)


def _report(*others: Result[Any, Any]) -> Report[Any, Any]:
    """The report of COLOURS and SHAPES. Each step has the outcome `Created` if `others` has no outcome for it."""
    by_context = {x.problem.context if isinstance(x, Failure) else x.value.context: x for x in others}
    return Report(
        tuple(Entry(step=step, item=item, outcome=by_context.get(step, _created(step))) for step, item in STEPS)
    )


def _vocabulary_handle(name: str) -> ControlledVocabularyHandle:
    return ControlledVocabularyHandle(server=SESSION.server, shortcode=SHORTCODE, name=name, iri=f"{name}-iri")


def _node_handle(name: str, parent: str | None = None) -> NodeHandle:
    return NodeHandle(
        server=SESSION.server,
        shortcode=SHORTCODE,
        vocabulary_name="colours",
        parent=parent,
        name=name,
        iri=f"{name}-iri",
    )


def _on_server(*handles: NodeHandle) -> Success[NodesOnServer]:
    """The nodes of COLOURS on the server. The siblings have the order of the handles."""
    parents = {"colours-iri": None, **{x.iri: x.name for x in handles}}
    children = {iri: Siblings(nodes=tuple(x for x in handles if x.parent == parent)) for iri, parent in parents.items()}
    return Success(NodesOnServer(children=children))


def _create_node(
    created: ControlledVocabularyNode,
    handle: ControlledVocabularyHandle | NodeHandle,
    *,
    position: int = 0,
    vocabulary_name: str = "colours",
) -> Any:
    parent = handle.name if isinstance(handle, NodeHandle) else None
    definition = NodeDefinition.from_node(created, vocabulary_name=vocabulary_name, parent=parent)
    return call.create_node(SESSION, SHORTCODE, definition, project=HANDLE, parent=handle, position=position)


def _create_vocabulary(vocabulary: ControlledVocabulary) -> Any:
    definition = ControlledVocabularyDefinition.from_controlled_vocabulary(vocabulary)
    return call.create_controlled_vocabulary(SESSION, SHORTCODE, definition, project=HANDLE)


def _written_names(primitives: Mock) -> list[str]:
    return [x.args[2].name for x in primitives.mock_calls if x[0].startswith("create_")]


@pytest.fixture
def primitives(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """The project exists, and each write succeeds. `mock_calls` has the calls in order."""
    mock = Mock()
    mock.read_project.return_value = Success(HANDLE)
    mock.create_controlled_vocabulary.side_effect = lambda _s, _c, x, **_: _created(x.as_context())
    mock.create_node.side_effect = lambda _s, _c, x, **_: _created(x.as_context())
    monkeypatch.setattr(operations_module, "read_project", mock.read_project)
    for name in ("create_controlled_vocabulary", "create_node", "read_nodes"):
        monkeypatch.setattr(primitives_module, name, getattr(mock, name))
    return mock


def _fail(
    primitives: Mock, problem: ControlledVocabularyProblem | AlreadyExists | ConnectionLostError, at: str
) -> None:
    """The write of the item with the name `at` does not succeed."""

    def write(_session: Session, _shortcode: str, definition: Any, **_: object) -> Result[Any, Any]:
        if definition.name != at:
            return _created(definition.as_context())
        if isinstance(problem, ConnectionLostError):
            raise problem
        return Failure(problem)

    primitives.create_controlled_vocabulary.side_effect = write
    primitives.create_node.side_effect = write


@pytest.fixture
def colours_exists(primitives: Mock) -> Mock:
    _fail(primitives, AlreadyExists(context=COLOURS_CONTEXT, iri="colours-iri"), "colours")
    return primitives


def test_each_node_follows_its_parent_and_gets_its_handle(primitives: Mock) -> None:
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report())
    warm, cold = COLOURS.nodes
    red, orange = warm.nodes
    assert primitives.mock_calls == [
        call.read_project(SESSION, SHORTCODE),
        _create_vocabulary(COLOURS),
        _create_node(warm, _vocabulary_handle("colours")),
        _create_node(red, _node_handle("warm")),
        _create_node(red.nodes[0], _node_handle("red", "warm")),
        _create_node(orange, _node_handle("warm"), position=1),
        _create_node(cold, _vocabulary_handle("colours"), position=1),
        _create_vocabulary(SHAPES),
        _create_node(SHAPES.nodes[0], _vocabulary_handle("shapes"), vocabulary_name="shapes"),
    ]


def test_a_vocabulary_that_exists_gets_only_its_missing_nodes(colours_exists: Mock) -> None:
    handles = [_node_handle(x) for x in ("cold", "only-on-the-server", "warm")]
    colours_exists.read_nodes.return_value = _on_server(*handles, _node_handle("red", "warm"))
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(*(_existing(x) for x in (COLOURS_CONTEXT, WARM, RED, COLD))))
    red, orange = COLOURS.nodes[0].nodes
    assert colours_exists.mock_calls == [
        call.read_project(SESSION, SHORTCODE),
        _create_vocabulary(COLOURS),
        call.read_nodes(SESSION, SHORTCODE, "colours", vocabulary=_vocabulary_handle("colours")),
        _create_node(red.nodes[0], _node_handle("red", "warm")),
        _create_node(orange, _node_handle("warm"), position=1),
        _create_vocabulary(SHAPES),
        _create_node(SHAPES.nodes[0], _vocabulary_handle("shapes"), vocabulary_name="shapes"),
    ]


def test_a_node_at_another_place_does_not_count_as_existing(colours_exists: Mock) -> None:
    rejected = Failure(Rejected(context=RED, reason="The name is used."))
    colours_exists.read_nodes.return_value = _on_server(_node_handle("warm"), _node_handle("red"))
    colours_exists.create_node.side_effect = lambda _s, _c, x, **_: (
        rejected if x.name == "red" else _created(x.as_context())
    )
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    expected = _report(_existing(COLOURS_CONTEXT), _existing(WARM), rejected, _blocked(CRIMSON, RED))
    assert result == Success(expected)


def test_a_name_below_two_parents_is_two_nodes(colours_exists: Mock) -> None:
    """DSP-API refuses such a name now, but old vocabularies have it."""
    warm_1, warm_2 = (replace(_node_handle("1", x), iri=f"{x}-1-iri") for x in ("warm", "cold"))
    children = {
        "colours-iri": Siblings(nodes=(_node_handle("warm"), _node_handle("cold"))),
        "warm-iri": Siblings(nodes=(warm_1,)),
        "cold-iri": Siblings(nodes=(warm_2,)),
        "warm-1-iri": Siblings(nodes=(_node_handle("a", "1"),)),
        "cold-1-iri": Siblings(nodes=(None, None, _node_handle("a", "1"))),
    }
    colours_exists.read_nodes.return_value = Success(NodesOnServer(children=children))
    new = _node("new")
    vocabulary = _vocabulary("colours", _node("warm", _node("1", _node("a"), new)))
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [vocabulary])
    outcomes = [x.outcome for x in result.expect().entries]
    node_1 = Success(Existing(context=NodeContext(node="1"), iri="warm-1-iri"))
    assert outcomes[2:] == [node_1, _existing(NodeContext(node="a")), _created(NodeContext(node="new"))]
    assert [x for x in colours_exists.mock_calls if x[0] == "create_node"] == [_create_node(new, warm_1, position=1)]
    colours_exists.read_nodes.assert_called_once()


def test_a_node_of_another_vocabulary_does_not_count_as_existing(colours_exists: Mock) -> None:
    rejected = Failure(Rejected(context=ROUND, reason="The name is used."))
    colours_exists.read_nodes.return_value = _on_server(_node_handle("round"))
    colours_exists.create_node.side_effect = lambda _s, _c, x, **_: (
        rejected if x.name == "round" else _created(x.as_context())
    )
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(_existing(COLOURS_CONTEXT), rejected))


def test_a_node_that_appears_during_the_run_exists(primitives: Mock) -> None:
    """The run reads the nodes again, because the other client can also have created siblings and sub-nodes."""
    _fail(primitives, AlreadyExists(context=WARM, iri="warm-iri"), "warm")
    handles = [_node_handle("other"), _node_handle("warm"), _node_handle("orange", "warm")]
    primitives.read_nodes.return_value = _on_server(*handles)
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(_existing(WARM), _existing(ORANGE)))
    warm, cold = COLOURS.nodes
    red = warm.nodes[0]
    assert [x for x in primitives.mock_calls if x[0] == "create_node"][1:4] == [
        _create_node(red, _node_handle("warm")),
        _create_node(red.nodes[0], _node_handle("red", "warm")),
        _create_node(cold, _vocabulary_handle("colours"), position=2),
    ]
    primitives.read_nodes.assert_called_once()


def test_all_levels_below_a_node_that_appears_during_the_run_exist(primitives: Mock) -> None:
    _fail(primitives, AlreadyExists(context=WARM, iri="warm-iri"), "warm")
    handles = [_node_handle("warm"), _node_handle("red", "warm"), _node_handle("crimson", "red")]
    primitives.read_nodes.return_value = _on_server(*handles)
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(_existing(WARM), _existing(RED), _existing(CRIMSON)))
    assert _written_names(primitives) == ["colours", "warm", "orange", "cold", "shapes", "round"]
    assert primitives.read_nodes.mock_calls == [
        call(SESSION, SHORTCODE, "colours", vocabulary=_vocabulary_handle("colours"))
    ]


def test_a_vocabulary_that_disappears_after_a_node_appeared(primitives: Mock) -> None:
    _fail(primitives, AlreadyExists(context=WARM, iri="warm-iri"), "warm")
    missing = Failure(NotFound(context=COLOURS_CONTEXT))
    primitives.read_nodes.return_value = missing
    entries = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS]).expect_report().entries
    assert [x.outcome for x in entries if x.step in (WARM, RED)] == [missing, _blocked(RED, WARM)]


class TestOrderOfSiblings:
    """`_order_after_run` applies the positions as the server does."""

    @pytest.mark.parametrize(
        ("on_server", "in_input", "expected"),
        [
            pytest.param("", "abc", "abc", id="new siblings"),
            pytest.param("ac", "abc", "abc", id="between two that exist"),
            pytest.param("bc", "abc", "abc", id="first"),
            pytest.param("ab", "abc", "abc", id="last"),
            pytest.param("ad", "abcd", "abcd", id="two at one place"),
            pytest.param("ac", "xaybzc", "xaybzc", id="at many places"),
            pytest.param("1a2c3", "abc", "1ab2c3", id="siblings that only the server has"),
            pytest.param("12", "ab", "ab12", id="only siblings that the input does not have"),
            pytest.param("ca", "abcd", "cdab", id="the server has another order"),
            pytest.param("_a_c", "abc", "_ab_c", id="siblings without a name"),
        ],
    )
    @pytest.mark.parametrize("parent", [None, "warm"])
    def test_a_new_node_follows_its_nearest_preceding_sibling(
        self, colours_exists: Mock, on_server: str, in_input: str, expected: str, parent: str | None
    ) -> None:
        assert self._order_after_run(colours_exists, on_server, in_input, parent=parent) == expected
        colours_exists.read_nodes.assert_called_once()

    @pytest.mark.parametrize(
        ("on_server", "failed", "expected"),
        [("", "b", "acd"), ("", "a", "bcd"), ("ad", "b", "acd"), ("d", "a", "bcd"), ("1a2", "bc", "1ad2")],
    )
    def test_a_failed_sibling_does_not_count(
        self, colours_exists: Mock, on_server: str, failed: str, expected: str
    ) -> None:
        assert self._order_after_run(colours_exists, on_server, "abcd", failed=failed) == expected

    def _order_after_run(
        self, primitives: Mock, on_server: str, in_input: str, *, parent: str | None = None, failed: str = ""
    ) -> str:
        """Each letter is the name of a node, and `_` is a node without a name."""
        order = list(on_server)

        def create_node(_s: Session, _c: str, definition: NodeDefinition, *, position: int, **_: object) -> Any:
            if definition.name in failed:
                return Failure(Rejected(context=definition.as_context(), reason="no"))
            assert position <= len(order)
            order.insert(position, definition.name)
            return _created(definition.as_context())

        siblings = Siblings(nodes=tuple(None if x == "_" else _node_handle(x, parent) for x in on_server))
        children = {"colours-iri": siblings}
        if parent is not None:
            children = {"colours-iri": Siblings(nodes=(_node_handle(parent),)), f"{parent}-iri": siblings}
        primitives.read_nodes.return_value = Success(NodesOnServer(children=children))
        primitives.create_node.side_effect = create_node
        nodes = [_node(x) for x in in_input]
        tree = nodes if parent is None else [_node(parent, *nodes)]
        create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [_vocabulary("colours", *tree)]).expect_report()
        return "".join(order)


def test_a_vocabulary_that_exists_without_nodes_in_the_input_needs_no_read(colours_exists: Mock) -> None:
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [replace(COLOURS, nodes=())])
    entry = Entry(step=COLOURS_CONTEXT, item=COLOURS_CONTEXT, outcome=_existing(COLOURS_CONTEXT))
    assert result == Success(Report((entry,)))
    colours_exists.read_nodes.assert_not_called()


def test_a_vocabulary_that_disappears_blocks_its_nodes(colours_exists: Mock) -> None:
    missing = Failure(NotFound(context=COLOURS_CONTEXT))
    colours_exists.read_nodes.return_value = missing
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(missing, *ALL_NODES_BLOCKED))


@pytest.mark.parametrize(
    "problem", [Rejected(context=WARM, reason="no"), MissingRight(context=WARM, needs=RequiredRole.PROJECT_ADMIN)]
)
def test_a_failed_node_blocks_only_the_nodes_below_it(primitives: Mock, problem: ControlledVocabularyProblem) -> None:
    _fail(primitives, problem, "warm")
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    blocked = [_blocked(RED, WARM), _blocked(CRIMSON, RED), _blocked(ORANGE, WARM)]
    assert result == Success(_report(Failure(problem), *blocked))
    assert _written_names(primitives) == ["colours", "warm", "cold", "shapes", "round"]


def test_a_failed_vocabulary_blocks_only_its_nodes(primitives: Mock) -> None:
    problem = Rejected(context=COLOURS_CONTEXT, reason="no")
    _fail(primitives, problem, "colours")
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    assert result == Success(_report(Failure(problem), *ALL_NODES_BLOCKED))


def test_a_defect_stops_the_run(primitives: Mock) -> None:
    _fail(primitives, DEFECT, "red")
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES])
    not_reached = [_blocked(x, None) for x in (CRIMSON, ORANGE, COLD, SHAPES_CONTEXT, ROUND)]
    report = _report(Failure(OutcomeUnknown(context=RED)), *not_reached)
    assert result == Failure(Stopped(context=PROJECT, report=report, cause=DEFECT))


class TestBeforeTheFirstWrite:
    @pytest.mark.parametrize(
        ("vocabularies", "name", "context"),
        [
            ([_vocabulary("a"), _vocabulary("a")], "a", ControlledVocabularyContext(controlled_vocabulary="a")),
            ([_vocabulary("a", _node("x")), _vocabulary("b", _node("y", _node("x")))], "x", NodeContext(node="x")),
            (
                [_vocabulary("a", _node("b")), _vocabulary("b")],
                "b",
                ControlledVocabularyContext(controlled_vocabulary="b"),
            ),
            ([_vocabulary("a", _node("a"))], "a", ControlledVocabularyContext(controlled_vocabulary="a")),
            (
                [_vocabulary("a", _node("x", _node("x")))],
                "x",
                ControlledVocabularyContext(controlled_vocabulary="a"),
            ),
        ],
    )
    def test_a_name_that_occurs_twice(
        self, primitives: Mock, vocabularies: list[ControlledVocabulary], name: str, context: Context
    ) -> None:
        problem = ProblemDetails(detail=DuplicateName(name=name), context=context)
        result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, vocabularies)
        assert result == Failure(InvalidInput(context=PROJECT, problems=(problem,)))
        assert primitives.mock_calls == []

    def test_all_problems_of_the_input_at_once(self, primitives: Mock) -> None:
        nodes = [_node(x) for x in ("z", "y", "x", "w", "v")]
        vocabularies = [replace(_vocabulary("a", *nodes), name=""), _vocabulary("b", *nodes)]
        problems = (
            ProblemDetails(
                detail=EmptyValue(field="name"), context=ControlledVocabularyContext(controlled_vocabulary="")
            ),
            *(ProblemDetails(detail=DuplicateName(name=x), context=NodeContext(node=x)) for x in "vwxyz"),
        )
        result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, vocabularies)
        assert result == Failure(InvalidInput(context=PROJECT, problems=problems))
        assert primitives.mock_calls == []

    def test_the_project_does_not_exist(self, primitives: Mock) -> None:
        primitives.read_project.return_value = Failure(NotFound(context=PROJECT))
        result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS])
        assert result == Failure(NotFound(context=PROJECT))
        assert primitives.mock_calls == [call.read_project(SESSION, SHORTCODE)]

    def test_a_defect_of_the_read(self, primitives: Mock) -> None:
        primitives.read_project.side_effect = DEFECT
        result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS])
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))


@pytest.mark.usefixtures("primitives")
def test_the_progress_has_one_event_for_each_entry() -> None:
    events: list[Progress[Created | Existing, ControlledVocabularyProblem]] = []
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS, SHAPES], on_progress=events.append)
    assert tuple(x.entry for x in events) == result.expect().entries
    assert [(x.done, x.total) for x in events] == [(x, 8) for x in range(1, 9)]


@pytest.mark.usefixtures("primitives")
def test_no_items_give_an_empty_report() -> None:
    assert create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, []) == Success(Report(()))


@pytest.mark.usefixtures("primitives")
def test_the_types_name_each_problem() -> None:
    result = create_or_skip_controlled_vocabularies(SESSION, SHORTCODE, [COLOURS])
    assert isinstance(result, Success)
    assert_type(result.value, Report[Created | Existing, NotFound | MissingRight | Rejected])
    assert_type(result.expect().succeeded, tuple[Created | Existing, ...])
