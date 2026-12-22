from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING
from typing import Any
from unittest.mock import Mock

import pytest

from dsp_vre._core.models.errors import ConnectionLostError
from dsp_vre._core.models.errors import DefectError
from dsp_vre._core.models.errors import MalformedAnswerError
from dsp_vre._core.models.errors import NotAttemptedError
from dsp_vre._core.models.errors import NotLoggedInError
from dsp_vre._core.models.errors import OutcomeUnknownError
from dsp_vre._core.models.errors import RejectedError
from dsp_vre._core.models.errors import ServerError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import NotAttempted
from dsp_vre._core.models.problems import OutcomeUnknown
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import Stopped
from dsp_vre._core.models.report import Entry
from dsp_vre._core.models.report import Progress
from dsp_vre._core.models.report import Report
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import KnownValues
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import depth_first
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.run import treat_existing
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.contexts import ProjectContext

if TYPE_CHECKING:
    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Result

type AnyOutcome = Result[Done, Any]

A, B, C, D, E = (NodeContext(node=x) for x in "abcde")
RUN = ProjectContext(shortcode="0854")
DEFECT = ConnectionLostError("No answer.")


def _created(context: NodeContext) -> Success[Created]:
    return Success(Created(context=context, iri=f"iri:{context.node}"))


def _rejected(context: NodeContext) -> Failure[Rejected]:
    return Failure(Rejected(context=context, reason="no"))


def _not_attempted(context: NodeContext, by: NodeContext | None) -> Failure[NotAttempted]:
    return Failure(NotAttempted(context=context, blocked_by=by))


def _unknown(context: NodeContext) -> Failure[OutcomeUnknown]:
    return Failure(OutcomeUnknown(context=context))


def _step(
    context: NodeContext, *needs: NodeContext, outcome: AnyOutcome | DefectError | None = None
) -> Step[Done, Rejected]:
    """A step that writes its item, or has the given outcome. It is its own item of the input."""
    run = Mock(side_effect=[outcome or _created(context)])
    return Step(context=context, item=context, run=run, needs=needs)


def _entries(*outcomes: tuple[NodeContext, AnyOutcome]) -> tuple[Entry[AnyOutcome], ...]:
    return tuple(Entry(step=context, item=context, outcome=outcome) for context, outcome in outcomes)


def _order(*steps: Step[Done, Rejected]) -> str:
    return "".join(x.context.node for x in depth_first(steps) if isinstance(x.context, NodeContext))


class TestOrder:
    def test_independent_steps_keep_their_order(self) -> None:
        assert _order(_step(B), _step(A), _step(C)) == "bac"

    def test_a_step_comes_after_the_steps_that_it_needs(self) -> None:
        assert _order(_step(A, B), _step(B, C), _step(C)) == "cba"

    def test_a_tree_goes_depth_first_also_if_the_input_goes_level_by_level(self) -> None:
        assert _order(_step(A), _step(B, A), _step(C, A), _step(D, B), _step(E, C)) == "abdce"

    def test_a_step_with_several_needs_comes_directly_after_the_last_one(self) -> None:
        # the data model `a`, the class `b` with its visibility `c`, the property `d`, and the cardinality `e`
        assert _order(_step(A), _step(B, A), _step(D, A), _step(E, B, D), _step(C, B)) == "abcde"

    def test_a_need_that_no_step_has_is_no_condition(self) -> None:
        assert _order(_step(A, D), _step(B)) == "ab"

    def test_a_long_chain(self) -> None:
        nodes = [NodeContext(node=str(x)) for x in range(3000)]
        chain = [_step(node, *nodes[number : number + 1]) for number, node in enumerate(nodes[1:])]
        steps = [*reversed(chain), _step(nodes[0])]
        assert [x.context for x in depth_first(steps)] == nodes

    def test_two_steps_with_the_same_context_are_an_error_of_the_plan(self) -> None:
        with pytest.raises(ValueError, match="same context: node='a'"):
            depth_first([_step(A), _step(A), _step(B, A)])

    def test_a_circle_is_an_error_of_the_plan(self) -> None:
        with pytest.raises(ValueError, match="circle: node='b', node='c'"):
            depth_first([_step(A), _step(B, C), _step(C, B)])


class TestFailures:
    def test_a_failure_blocks_only_the_steps_that_need_it(self) -> None:
        steps = [_step(A, outcome=_rejected(A)), _step(B, A), _step(C, B), _step(D), _step(E, D)]
        assert run_steps(RUN, steps) == Success(
            Report(
                _entries(
                    (A, _rejected(A)),
                    (B, _not_attempted(B, by=A)),
                    (C, _not_attempted(C, by=B)),
                    (D, _created(D)),
                    (E, _created(E)),
                )
            )
        )

    def test_an_entry_names_its_step_and_its_item(self) -> None:
        # the context of a problem can be another one, for example a group that is missing
        step: Step[Done, Rejected] = Step(context=B, item=A, run=lambda _: _rejected(D))
        assert run_steps(RUN, [step]) == Success(Report((Entry(step=B, item=A, outcome=_rejected(D)),)))

    def test_a_plan_without_steps(self) -> None:
        assert run_steps(RUN, []) == Success(Report(()))


class TestDefects:
    @pytest.mark.parametrize("defect", [DEFECT, NotLoggedInError("401"), ServerError("500"), MalformedAnswerError("x")])
    def test_a_defect_ends_the_run(self, defect: DefectError) -> None:
        steps = [_step(A), _step(B, outcome=defect), _step(C)]
        report = Report(_entries((A, _created(A)), (B, _unknown(B)), (C, _not_attempted(C, by=None))))
        assert run_steps(RUN, steps) == Failure(Stopped(context=RUN, report=report, cause=defect))

    def test_a_step_that_a_failure_blocks_still_names_the_failure(self) -> None:
        steps = [_step(A, outcome=_rejected(A)), _step(B, outcome=DEFECT), _step(C, A, B), _step(D, C), _step(E, B)]
        result = run_steps(RUN, steps)
        assert isinstance(result, Failure)
        stopped: Stopped[Done, Rejected] = result.problem  # mypy checks that the report keeps its types
        problems: tuple[Rejected | NotAttempted | OutcomeUnknown, ...] = stopped.report.failed
        expected = (
            _rejected(A),
            _unknown(B),
            _not_attempted(C, by=A),
            _not_attempted(D, by=C),
            _not_attempted(E, by=None),
        )
        assert problems == tuple(x.problem for x in expected)
        with pytest.raises(OutcomeUnknownError):
            stopped.report.entries[1].outcome.expect()
        with pytest.raises(NotAttemptedError):
            stopped.report.entries[2].outcome.expect()

    def test_expect_raises_the_defect_itself(self) -> None:
        with pytest.raises(ConnectionLostError) as error:
            run_steps(RUN, [_step(A, outcome=DEFECT)]).expect()
        assert error.value is DEFECT

    def test_expect_report_raises_the_defect_itself(self) -> None:
        with pytest.raises(ConnectionLostError) as error:
            run_steps(RUN, [_step(A), _step(B, outcome=DEFECT)]).expect_report()
        assert error.value is DEFECT

    def test_an_exception_that_is_no_defect_is_a_bug_and_leaves_the_run(self) -> None:
        step: Step[Done, Rejected] = Step(context=A, item=A, run=Mock(side_effect=KeyError("a")))
        with pytest.raises(KeyError):
            run_steps(RUN, [step])


@dataclass(frozen=True)
class _Version:
    number: int


@dataclass(frozen=True)
class _Handle:
    iri: str


class TestKnownValues:
    def test_a_step_passes_a_value_to_a_later_step(self) -> None:
        seen: list[_Version | None] = []

        def write(context: NodeContext, number: int, known_values: KnownValues) -> Result[Done, Rejected]:
            seen.append(known_values.get(RUN, _Version))
            known_values.keep(RUN, _Version(number))
            return _created(context)

        steps: list[Step[Done, Rejected]] = [
            Step(context=A, item=A, run=lambda known_values: write(A, 1, known_values)),
            Step(context=B, item=B, run=lambda known_values: write(B, 2, known_values)),
            Step(context=C, item=C, run=lambda known_values: write(C, 3, known_values)),
        ]
        run_steps(RUN, steps).expect()
        assert seen == [None, _Version(1), _Version(2)]
        run_steps(RUN, steps[:1]).expect()
        assert seen[-1] is None

    def test_a_known_value_belongs_to_its_item_and_its_class(self) -> None:
        known_values = KnownValues()
        known_values.keep(A, _Version(1))
        known_values.keep(B, _Version(2))
        known_values.keep(A, _Handle("iri"))
        assert (known_values.get(A, _Version), known_values.get(B, _Version)) == (_Version(1), _Version(2))
        assert (known_values.get(A, _Handle), known_values.get(B, _Handle)) == (_Handle("iri"), None)

    def test_a_known_value_that_is_no_longer_valid(self) -> None:
        known_values = KnownValues()
        known_values.keep(A, _Version(1))
        known_values.drop(A, _Version)
        known_values.drop(A, _Version)
        assert known_values.get(A, _Version) is None


class TestProgress:
    @pytest.mark.parametrize(
        "steps",
        [
            pytest.param([_step(A), _step(B, outcome=_rejected(B)), _step(C, B)], id="a blocked step"),
            pytest.param([_step(A), _step(B, outcome=DEFECT), _step(C, B)], id="a stopped run"),
        ],
    )
    def test_each_entry_has_one_event(self, steps: list[Step[Done, Rejected]]) -> None:
        events: list[Progress[Done, Rejected]] = []
        result = run_steps(RUN, steps, on_progress=events.append)
        report: Report[Done, Any] = result.value if isinstance(result, Success) else result.problem.report
        assert events == [Progress(done=x, total=3, entry=entry) for x, entry in enumerate(report.entries, start=1)]
        assert len(events) == 3

    @pytest.mark.parametrize("outcome", [_created(B), DEFECT])
    def test_an_exception_of_the_callback_does_not_change_the_result(
        self, outcome: AnyOutcome | DefectError, caplog: pytest.LogCaptureFixture
    ) -> None:
        def steps() -> list[Step[Done, Rejected]]:
            return [_step(A), _step(B, outcome=outcome), _step(C)]

        callback = Mock(side_effect=RuntimeError("bug of the caller"))
        with caplog.at_level(logging.ERROR, logger="dsp_vre"):
            result = run_steps(RUN, steps(), on_progress=callback)
        assert result == run_steps(RUN, steps())
        callback.assert_called_once()
        assert "bug of the caller" in caplog.text

    def test_an_interrupt_in_the_callback_ends_the_run(self) -> None:
        with pytest.raises(KeyboardInterrupt):
            run_steps(RUN, [_step(A)], on_progress=Mock(side_effect=KeyboardInterrupt))


class TestReport:
    # `b` is a second step of the item `a`, and `d` has no entry
    ENTRIES: tuple[Entry[Result[Done, Rejected]], ...] = (
        Entry(step=A, item=A, outcome=_created(A)),
        Entry(step=C, item=C, outcome=_created(C)),
        Entry(step=B, item=A, outcome=_rejected(B)),
    )
    REPORT: Report[Done, Rejected] = Report(ENTRIES)

    def test_the_successes_and_the_failures(self) -> None:
        assert self.REPORT.succeeded == (_created(A).value, _created(C).value)
        assert self.REPORT.failed == (_rejected(B).problem,)
        assert self.REPORT.failures == (self.ENTRIES[2],)

    def test_the_items_of_the_input(self) -> None:
        assert self.REPORT.items == (A, C)
        assert self.REPORT.of(A) == Report((self.ENTRIES[0], self.ENTRIES[2]))
        assert self.REPORT.of(D) == Report(())

    def test_an_item_is_complete_if_it_has_steps_and_all_succeeded(self) -> None:
        assert [self.REPORT.is_complete(x) for x in (A, C, D)] == [False, True, False]

    def test_the_text_of_an_entry_is_the_text_of_its_outcome(self) -> None:
        assert self.ENTRIES[0].to_string() == "node='a': created."
        assert self.REPORT.failures[0].to_string() == "node='b': the server rejected the item. no"

    def test_the_text_of_an_entry_names_the_item_of_the_problem(self) -> None:
        entry = Entry(step=B, item=A, outcome=_rejected(D))
        assert entry.to_string() == "node='d': the server rejected the item. no"

    def test_the_text_of_a_report_has_one_line_for_each_entry(self) -> None:
        assert self.REPORT.to_string() == (
            "node='a': created.\nnode='c': created.\nnode='b': the server rejected the item. no"
        )

    def test_the_text_of_an_empty_report_is_empty(self) -> None:
        assert self.REPORT.of(D).to_string() == ""

    @pytest.mark.parametrize("complete", [REPORT.of(C), REPORT.of(D)], ids=["one entry", "no entry"])
    def test_expect_gives_a_report_without_failures(self, complete: Report[Done, Rejected]) -> None:
        result: Result[Report[Done, Rejected], Rejected] = Success(complete)
        report: Report[Done, Rejected] = result.expect()
        assert report is complete
        assert result.expect_report() is complete

    def test_expect_report_gives_a_report_with_failures(self) -> None:
        result: Result[Report[Done, Rejected], Rejected] = Success(self.REPORT)
        report: Report[Done, Rejected] = result.expect_report()
        assert report is self.REPORT

    def test_expect_raises_the_first_failure_after_the_run(self) -> None:
        independent = Mock(return_value=_created(C))
        steps = [_step(A, outcome=_rejected(A)), _step(B, outcome=_rejected(B))]
        steps.append(Step(context=C, item=C, run=independent))
        result = run_steps(RUN, steps)
        assert result.expect_report().failed == (_rejected(A).problem, _rejected(B).problem)
        with pytest.raises(RejectedError) as error:
            result.expect()
        assert error.value.problem == _rejected(A).problem
        independent.assert_called_once()

    def test_a_value_that_is_no_report_has_only_expect(self) -> None:
        result: Result[str, Rejected] = Success("value")
        assert result.expect() == "value"
        result.expect_report()  # type: ignore[misc]


class TestExisting:
    EXISTS: Failure[AlreadyExists | Rejected] = Failure(AlreadyExists(context=A, iri="iri:a"))

    def test_skip_existing_makes_an_item_that_exists_a_success(self) -> None:
        result: Result[Created | Existing, Rejected] = skip_existing(self.EXISTS)  # mypy checks the problems
        assert result == Success(Existing(context=A, iri="iri:a"))

    def test_treat_existing_gives_the_answer_of_the_check(self) -> None:
        treat = Mock(return_value=_rejected(D))
        assert treat_existing(self.EXISTS, treat) == _rejected(D)
        treat.assert_called_once_with(self.EXISTS.problem)

    @pytest.mark.parametrize("result", [_created(A), _rejected(A)])
    def test_each_other_result_stays(self, result: Result[Created, AlreadyExists | Rejected]) -> None:
        treat = Mock()
        assert treat_existing(result, treat) == skip_existing(result) == result
        treat.assert_not_called()


@pytest.mark.parametrize("result", [_created(A), _rejected(A)])
def test_a_read_keeps_its_result(result: Result[Created, Rejected]) -> None:
    assert read_or_stop(RUN, lambda: result) == result


def test_a_defect_of_a_read_is_a_stop_with_an_empty_report() -> None:
    result: Result[Created, Stopped[Done, Rejected]] = read_or_stop(RUN, Mock(side_effect=DEFECT))
    assert result == Failure(Stopped(context=RUN, report=Report(()), cause=DEFECT))
