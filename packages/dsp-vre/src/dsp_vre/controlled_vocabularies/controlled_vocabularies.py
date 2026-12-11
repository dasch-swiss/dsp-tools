"""Controlled vocabularies: their factories and the operation. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.existing import project_iri
from dsp_vre._create.existing import read_controlled_vocabularies
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import input_problems
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.results import Failure

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Comment
    from dsp_vre.models.texts import Label


def controlled_vocabulary(
    *,
    name: str,
    label: Label,
    comment: Comment,
    nodes: Sequence[ControlledVocabularyNode],
) -> ControlledVocabulary:
    """Build a controlled vocabulary."""
    return ControlledVocabulary(name=name, label=label, comment=comment, nodes=to_tuple(nodes, "nodes"))


def node(
    *,
    name: str,
    label: Label,
    comment: Comment | None = None,
    nodes: Sequence[ControlledVocabularyNode] = (),
) -> ControlledVocabularyNode:
    """Build a node of a controlled vocabulary."""
    return ControlledVocabularyNode(name=name, label=label, comment=comment, nodes=to_tuple(nodes, "nodes"))


def add_controlled_vocabulary(
    session: Session,
    *,
    shortcode: str,
    controlled_vocabularies: ControlledVocabulary | Sequence[ControlledVocabulary],
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Add one or more controlled vocabularies to the project. The project must exist.
    A vocabulary whose name is in the project exists: the result reports it as skipped. Its nodes are not compared.
    """
    items = (
        (controlled_vocabularies,)
        if isinstance(controlled_vocabularies, ControlledVocabulary)
        else to_tuple(controlled_vocabularies, "controlled_vocabularies")
    )
    project_input = ProjectInput(shortcode=shortcode, controlled_vocabularies=items)
    iri = project_iri(session, shortcode)
    if isinstance(iri, Failure):
        return iri
    try:
        existing = read_controlled_vocabularies(session, shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if problems := input_problems(project_input, existing):
        return Failure(problems=problems)
    ctx = writes.WriteContext(
        session=session,
        project_iri=iri,
        project_input=project_input,
        existing=existing,
        send=on_progress or ignore_event,
    )
    try:
        step, _ = writes.controlled_vocabularies(ctx)
    except SERVER_ERRORS as error:
        step = StepResult(failed=(server_problem(error, session.server),))
    return to_result([step])
