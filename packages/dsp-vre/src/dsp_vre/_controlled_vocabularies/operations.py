"""The operation writes controlled vocabularies. Write them before the properties that refer to them."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from dsp_vre._controlled_vocabularies import primitives
from dsp_vre._controlled_vocabularies.models.definitions import ControlledVocabularyDefinition
from dsp_vre._controlled_vocabularies.models.definitions import NodeDefinition
from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._controlled_vocabularies.models.handles import NodeHandle
from dsp_vre._controlled_vocabularies.models.handles import NodesOnServer
from dsp_vre._controlled_vocabularies.models.handles import Siblings
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.validation import invalid_input
from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._project.primitives import read_project
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Iterator
    from collections.abc import Sequence

    from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
    from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
    from dsp_vre._controlled_vocabularies.models.problems import ControlledVocabularyProblem
    from dsp_vre._core.models.problems import InvalidInput
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import Stopped
    from dsp_vre._core.models.report import Progress
    from dsp_vre._core.models.report import Report
    from dsp_vre._core.models.results import Result
    from dsp_vre._core.models.step import KnownValues
    from dsp_vre._models.session import Session
    from dsp_vre._project.models.handle import ProjectHandle


def create_or_skip_controlled_vocabularies(
    session: Session,
    shortcode: str,
    controlled_vocabularies: Sequence[ControlledVocabulary],
    *,
    on_progress: Callable[[Progress[Created | Existing, ControlledVocabularyProblem]], None] | None = None,
) -> Result[
    Report[Created | Existing, ControlledVocabularyProblem],
    InvalidInput | NotFound | Stopped[Created | Existing, ControlledVocabularyProblem],
]:
    """
    Create controlled vocabularies and their nodes in the project. The project must exist.
    Needs a project admin or a system admin.

    Each controlled vocabulary and each node is one write with one entry in the report:

    - A controlled vocabulary exists if a controlled vocabulary of the project has its name. Its entry is then
      [`Existing`][dsp_vre.vre_results.Existing], and the operation writes its missing nodes.
    - A node exists if the controlled vocabulary has a node with its name below the same parent. Its entry is then
      [`Existing`][dsp_vre.vre_results.Existing], and the operation writes its missing sub-nodes.

    The operation does not change an item that exists, and does not compare its label, its comment and its position with
    the input. It does not report or remove the nodes that only the server has.

    The nodes of a new controlled vocabulary have the order of the input. If the controlled vocabulary exists, a new
    node comes directly after the nearest sibling before it in the input that the server has. If the server has none
    of them, the new node is the first sibling. The nodes that exist keep their order.

    The operation writes each node before its sub-nodes. If a controlled vocabulary or a node fails, all nodes below it
    are [`NotAttempted`][dsp_vre.vre_results.NotAttempted]. Each other item is written.
    Each name is unique in the project, for controlled vocabularies and nodes together. A name that occurs more than
    once in the input is [`InvalidInput`][dsp_vre.vre_results.InvalidInput]. A name that the project has at another
    place is [`Rejected`][dsp_vre.vre_results.Rejected].

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        controlled_vocabularies: The controlled vocabularies to create. Build each with
            [`controlled_vocabulary`][dsp_vre.vre_controlled_vocabularies.controlled_vocabulary].
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each controlled vocabulary and each node. The `item` of each entry is the
        [`ControlledVocabularyContext`][dsp_vre.vre_results.ControlledVocabularyContext] of the controlled vocabulary.
    """
    items = to_tuple(controlled_vocabularies, "controlled_vocabularies")
    context = ProjectContext(shortcode=shortcode)
    own_problems = [problem for x in items for problem in x.validate()]
    if invalid := invalid_input(context, [*own_problems, *_shared_name_problems(items)]):
        return invalid
    project = read_or_stop(context, lambda: read_project(session, shortcode))
    if isinstance(project, Failure):
        return project
    steps = [step for x in items for step in _vocabulary_steps(session, project.value, x)]
    return run_steps(context, steps, on_progress=on_progress)


def _shared_name_problems(items: tuple[ControlledVocabulary, ...]) -> list[ProblemDetails]:
    """
    One problem for each name that two controlled vocabularies share, with their own name or with the name of a node.
    `validate()` finds a name that two nodes of one controlled vocabulary share.
    """
    vocabulary_names = [x.name for x in items]
    counts = Counter([*vocabulary_names, *(name for x in items for name in sorted(x.node_names()))])
    return [
        ProblemDetails(
            detail=DuplicateName(name=name),
            context=ControlledVocabularyContext(controlled_vocabulary=name)
            if name in vocabulary_names
            else NodeContext(node=name),
        )
        for name, count in counts.items()
        if count > 1
    ]


def _vocabulary_steps(
    session: Session, project: ProjectHandle, vocabulary: ControlledVocabulary
) -> Iterator[Step[Created | Existing, ControlledVocabularyProblem]]:
    """
    The step of the vocabulary keeps its handle as a known value. If the vocabulary exists, it also keeps all its nodes
    on the server in their order. Thus the step of a node that exists sends no request, and the step of a new node
    knows its position.
    """
    definition = ControlledVocabularyDefinition.from_controlled_vocabulary(vocabulary)
    context = definition.as_context()

    def create(known_values: KnownValues) -> Result[Created | Existing, ControlledVocabularyProblem]:
        result: Result[Created | Existing, ControlledVocabularyProblem] = skip_existing(
            primitives.create_controlled_vocabulary(session, project.shortcode, definition, project=project)
        )
        if isinstance(result, Failure) or result.value.iri is None:
            return result
        handle = ControlledVocabularyHandle(
            server=project.server, shortcode=project.shortcode, name=definition.name, iri=result.value.iri
        )
        known_values.keep(context, handle)
        if isinstance(result.value, Existing) and vocabulary.nodes:
            nodes = primitives.read_nodes(session, project.shortcode, definition.name, vocabulary=handle)
            if isinstance(nodes, Failure):
                return nodes
            known_values.keep(context, nodes.value)
            known_values.keep(context, nodes.value.below(handle.iri))
        return result

    yield Step(context=context, item=context, run=create)
    yield from _sibling_steps(session, project, context, vocabulary.nodes, parent=None)


def _sibling_steps(
    session: Session,
    project: ProjectHandle,
    vocabulary: ControlledVocabularyContext,
    nodes: tuple[ControlledVocabularyNode, ...],
    *,
    parent: str | None,
) -> Iterator[Step[Created | Existing, ControlledVocabularyProblem]]:
    names = tuple(x.name for x in nodes)
    for index, node in enumerate(nodes):
        yield from _node_steps(session, project, vocabulary, node, parent=parent, preceding=names[:index])


def _node_steps(
    session: Session,
    project: ProjectHandle,
    vocabulary: ControlledVocabularyContext,
    node: ControlledVocabularyNode,
    *,
    parent: str | None,
    preceding: tuple[str, ...],
) -> Iterator[Step[Created | Existing, ControlledVocabularyProblem]]:
    """
    The step of the node, then the steps of all nodes below it. Each one needs only its direct parent.
    `preceding` has the names of the siblings before the node in the input. The step decides the position when it runs,
    because the write of a preceding sibling can fail.
    """
    definition = NodeDefinition.from_node(node, vocabulary_name=vocabulary.controlled_vocabulary, parent=parent)
    context, above = definition.as_context(), definition.parent_context()

    def create(known_values: KnownValues) -> Result[Created | Existing, ControlledVocabularyProblem]:
        on_server_above = known_values.get(above, NodeHandle) or known_values.get(above, ControlledVocabularyHandle)
        # a parent without `Siblings` is new, thus it has no nodes
        siblings = known_values.get(above, Siblings) or Siblings()
        if on_server := siblings.find(definition.name):
            known_values.keep(context, on_server)
            if nodes_on_server := known_values.get(vocabulary, NodesOnServer):
                known_values.keep(context, nodes_on_server.below(on_server.iri))
            return Success(Existing(context=context, iri=on_server.iri))
        position = siblings.position_after(preceding)
        result: Result[Created | Existing, ControlledVocabularyProblem] = skip_existing(
            primitives.create_node(
                session, project.shortcode, definition, project=project, parent=on_server_above, position=position
            )
        )
        if isinstance(result, Failure) or result.value.iri is None:
            return result
        handle = NodeHandle(
            server=project.server,
            shortcode=project.shortcode,
            vocabulary_name=definition.vocabulary_name,
            parent=parent,
            name=definition.name,
            iri=result.value.iri,
        )
        known_values.keep(context, handle)
        if isinstance(result.value, Created):
            known_values.keep(above, siblings.insert(handle, position))
            return result
        # another client created the node during the run, thus the nodes that the known values hold are out of date
        nodes = primitives.read_nodes(
            session,
            project.shortcode,
            definition.vocabulary_name,
            vocabulary=known_values.get(vocabulary, ControlledVocabularyHandle),
        )
        if isinstance(nodes, Failure):
            return nodes
        known_values.keep(vocabulary, nodes.value)
        known_values.keep(context, nodes.value.below(handle.iri))
        if on_server_above:
            known_values.keep(above, nodes.value.below(on_server_above.iri))
        return result

    yield Step(context=context, item=vocabulary, run=create, needs=(above,))
    yield from _sibling_steps(session, project, vocabulary, node.nodes, parent=node.name)
