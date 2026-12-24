"""
The run of an operation that writes: the steps in the order of their dependencies, and one report.

An operation makes one plan with all its steps, and gives it to `run_steps`. The rules are the same for each operation:

- A failure blocks only the steps that need the failed step. Each other step runs.
- A defect ends the run. The operation returns it as `Stopped`, with the report so far.
- Each entry of the report has one progress event.
"""

from __future__ import annotations

import logging
from collections import Counter
from collections import defaultdict
from typing import TYPE_CHECKING

from dsp_vre._core.models.errors import DefectError
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import NotAttempted
from dsp_vre._core.models.problems import OutcomeUnknown
from dsp_vre._core.models.problems import Stopped
from dsp_vre._core.models.report import Entry
from dsp_vre._core.models.report import Progress
from dsp_vre._core.models.report import Report
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import KnownValues

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence
    from typing import Never

    from dsp_vre._core.models.results import Done
    from dsp_vre._core.models.results import Problem
    from dsp_vre._core.models.results import Result
    from dsp_vre._core.models.step import Ordered
    from dsp_vre._core.models.step import Step
    from dsp_vre._models.contexts import Context

logger = logging.getLogger(__name__)


def run_steps[A: Done, P: Problem](
    context: Context,
    steps: Sequence[Step[A, P]],
    *,
    on_progress: Callable[[Progress[A, P]], None] | None = None,
) -> Result[Report[A, P], Stopped[A, P]]:
    """
    Run all steps of one operation. `context` is the operation as a whole, for `Stopped`.
    An exception of `on_progress` does not end the run: it is logged, and the callback gets no more events.
    """
    plan = depth_first(steps)
    send = _progress_sender(len(plan), on_progress)
    known_values = KnownValues()
    entries: list[Entry[Result[A, P | NotAttempted]]] = []
    failed: set[Context] = set()
    for number, step in enumerate(plan):
        outcome: Result[A, P | NotAttempted]
        if (blocker := _blocker(step, failed)) is not None:
            outcome = Failure(NotAttempted(context=step.context, blocked_by=blocker))
        else:
            try:
                outcome = step.run(known_values)
            except DefectError as defect:
                rest = _entries_after_defect(plan[number:], failed)
                for entry_after_defect in rest:
                    send(entry_after_defect)
                return Failure(Stopped(context=context, report=Report((*entries, *rest)), cause=defect))
        if isinstance(outcome, Failure):
            failed.add(step.context)
        entry = Entry(step=step.context, item=step.item, outcome=outcome)
        entries.append(entry)
        send(entry)
    return Success(Report(tuple(entries)))


def depth_first[S: Ordered](steps: Sequence[S]) -> list[S]:
    """
    Put each step after the steps that it needs, and directly after the last of them if possible.
    Thus the children of a node follow the node before its next sibling.
    The steps that become possible at the same time keep the order of the input. If a step must directly follow another
    one, put it before the other dependents, for example the visibility of a class before its sub-classes.

    Raises:
        ValueError: Two steps have the same context, or steps need each other in a circle.
    """
    contexts = {x.context for x in steps}
    if len(contexts) != len(steps):
        several = [x.to_string() for x, count in Counter(step.context for step in steps).items() if count > 1]
        raise ValueError(f"Several steps have the same context: {', '.join(several)}")
    open_needs = [{x for x in step.needs if x in contexts} for step in steps]
    dependents: dict[Context, list[int]] = defaultdict(list)
    for number, needs in enumerate(open_needs):
        for need in needs:
            dependents[need].append(number)
    ready = [number for number, needs in enumerate(open_needs) if not needs][::-1]
    order: list[int] = []
    while ready:
        number = ready.pop()
        order.append(number)
        done = steps[number].context
        possible = []
        for dependent in dependents[done]:
            open_needs[dependent].discard(done)
            if not open_needs[dependent]:
                possible.append(dependent)
        ready.extend(reversed(possible))
    if len(order) != len(steps):
        circle = ", ".join(steps[x].context.to_string() for x in range(len(steps)) if x not in order)
        raise ValueError(f"These steps need each other in a circle: {circle}")
    return [steps[x] for x in order]


def read_or_stop[A, B: Problem](
    context: Context, read: Callable[[], Result[A, B]]
) -> Result[A, B | Stopped[Never, Never]]:
    """
    Run a part of an operation that writes nothing, for example the read of the project before the plan.
    A defect becomes a `Stopped` with an empty report.
    """
    try:
        return read()
    except DefectError as defect:
        return Failure(Stopped(context=context, report=Report(()), cause=defect))


def treat_existing[A, P: Problem, B, Q: Problem](
    result: Result[A, AlreadyExists | P], treat: Callable[[AlreadyExists], Result[B, Q]]
) -> Result[A | B, P | Q]:
    """
    The result of a primitive, with the answer of `treat` in place of `AlreadyExists`.
    An operation with `or_ensure` in its name compares the item with the input in `treat`.
    A strict operation returns the result of the primitive as it is.
    """
    if isinstance(result, Success):
        return result
    if isinstance(result.problem, AlreadyExists):
        return treat(result.problem)
    return Failure(result.problem)


def skip_existing[A, P: Problem](result: Result[A, AlreadyExists | P]) -> Result[A | Existing, P]:
    """The result of a primitive, for an operation with `or_skip` in its name: an item that exists is `Existing`."""

    def skip(exists: AlreadyExists) -> Result[Existing, Never]:
        return Success(Existing(context=exists.context, iri=exists.iri))

    return treat_existing(result, skip)


def _blocker[A: Done, P: Problem](step: Step[A, P], failed: set[Context]) -> Context | None:
    return next((x for x in step.needs if x in failed), None)


def _entries_after_defect[A: Done, P: Problem](
    steps: Sequence[Step[A, P]], failed: set[Context]
) -> list[Entry[Failure[NotAttempted | OutcomeUnknown]]]:
    """
    The entries of the interrupted step and of all steps after it.
    A step that an earlier failure blocks names this failure. Each other step was not reached.
    """
    interrupted, *others = steps
    entries: list[Entry[Failure[NotAttempted | OutcomeUnknown]]] = [
        Entry(
            step=interrupted.context,
            item=interrupted.item,
            outcome=Failure(OutcomeUnknown(context=interrupted.context)),
        )
    ]
    blocked = set(failed)
    for step in others:
        if (blocker := _blocker(step, blocked)) is not None:
            blocked.add(step.context)
        problem = NotAttempted(context=step.context, blocked_by=blocker)
        entries.append(Entry(step=step.context, item=step.item, outcome=Failure(problem)))
    return entries


def _progress_sender[A: Done, P: Problem](
    total: int, on_progress: Callable[[Progress[A, P]], None] | None
) -> Callable[[Entry[Result[A, P | NotAttempted | OutcomeUnknown]]], None]:
    done = 0
    receiver = on_progress

    def send(entry: Entry[Result[A, P | NotAttempted | OutcomeUnknown]]) -> None:
        nonlocal done, receiver
        done += 1
        if receiver is None:
            return
        try:
            receiver(Progress(done=done, total=total, entry=entry))
        except Exception:
            logger.exception("The progress callback raised an exception. It gets no more events of this run.")
            receiver = None

    return send
