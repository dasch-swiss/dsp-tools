"""
The primitives of the controlled vocabularies: each function creates one vocabulary or one node, or reads what a write
needs.

The server has one namespace for the names of all vocabularies and all nodes of a project. A name that is in use at
another place is `Rejected`, because the server cannot create the item, and the item at the other place is not it.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING
from typing import Any
from urllib.parse import quote

from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._controlled_vocabularies.models.handles import NodeHandle
from dsp_vre._controlled_vocabularies.models.handles import NodesOnServer
from dsp_vre._controlled_vocabularies.models.handles import Siblings
from dsp_vre._core.http import call
from dsp_vre._core.models.problems import AlreadyExists
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.results import Created
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.refusals import ABSENT
from dsp_vre._core.refusals import known_answer
from dsp_vre._core.refusals import refused_write
from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._project.primitives import project_or_read

if TYPE_CHECKING:
    from collections.abc import Iterator

    from dsp_vre._controlled_vocabularies.models.definitions import ControlledVocabularyDefinition
    from dsp_vre._controlled_vocabularies.models.definitions import NodeDefinition
    from dsp_vre._controlled_vocabularies.models.problems import ControlledVocabularyProblem
    from dsp_vre._core.models.answer import JsonObject
    from dsp_vre._core.models.results import Result
    from dsp_vre._models.session import Session
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label
    from dsp_vre._project.models.handle import ProjectHandle


def create_controlled_vocabulary(
    session: Session,
    shortcode: str,
    vocabulary: ControlledVocabularyDefinition,
    *,
    project: ProjectHandle | None = None,
) -> Result[Created, AlreadyExists | ControlledVocabularyProblem]:
    """
    Create the controlled vocabulary in the project, without nodes. Needs a project admin.
    It exists if a controlled vocabulary of the project has its name.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    context = vocabulary.as_context()
    payload = {
        "projectIri": found.value.iri,
        "name": vocabulary.name,
        "labels": _texts(vocabulary.label),
        "comments": _texts(vocabulary.comment),
    }
    answer = call(session, "POST", "/admin/lists", payload=payload)
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("list", "listinfo", "id")))

    def find_reason() -> AlreadyExists | NotFound | None:
        on_server = read_controlled_vocabulary(session, shortcode, vocabulary.name)
        if isinstance(on_server, Success):
            return AlreadyExists(context=context, iri=on_server.value.iri)
        return None if on_server.problem.context == context else on_server.problem

    return refused_write(answer, context, find_reason, needs=RequiredRole.PROJECT_ADMIN)


def create_node(
    session: Session,
    shortcode: str,
    node: NodeDefinition,
    *,
    project: ProjectHandle | None = None,
    parent: ControlledVocabularyHandle | NodeHandle | None = None,
    position: int | None = None,
) -> Result[Created, AlreadyExists | ControlledVocabularyProblem]:
    """
    Create the node below its parent. Needs a project admin.
    It exists if a node with its name is below the same parent.

    `position` counts from 0. The server moves the siblings from this position on by one. `None` is the last position.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = project_or_read(session, shortcode, project)
    if isinstance(found, Failure):
        return found
    parent_iri = _parent_iri(session, shortcode, node, parent)
    if isinstance(parent_iri, Failure):
        return parent_iri
    context = node.as_context()
    payload: dict[str, Any] = {
        "parentNodeIri": parent_iri.value,
        "projectIri": found.value.iri,
        "name": node.name,
        "labels": _texts(node.label),
    }
    if node.comment:
        payload["comments"] = _texts(node.comment)
    if position is not None:
        payload["position"] = position
    answer = call(session, "POST", _item_path(parent_iri.value), payload=payload)
    if answer.ok:
        return Success(Created(context=context, iri=answer.json().text("nodeinfo", "id")))

    def find_reason() -> AlreadyExists | NotFound | None:
        nodes = read_nodes(session, shortcode, node.vocabulary_name)
        if isinstance(nodes, Failure):
            return nodes.problem
        if parent_iri.value not in nodes.value.children:
            return NotFound(context=node.parent_context())
        existing = nodes.value.below(parent_iri.value).find(node.name)
        return AlreadyExists(context=context, iri=existing.iri) if existing else None

    return refused_write(answer, context, find_reason, needs=RequiredRole.PROJECT_ADMIN)


def read_controlled_vocabulary(
    session: Session, shortcode: str, name: str
) -> Result[ControlledVocabularyHandle, NotFound]:
    """
    Read the handle of the controlled vocabulary. Needs no right.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    found = read_controlled_vocabularies(session, shortcode)
    if isinstance(found, Failure):
        return found
    if name not in found.value:
        return Failure(NotFound(context=ControlledVocabularyContext(controlled_vocabulary=name)))
    return Success(found.value[name])


def read_controlled_vocabularies(
    session: Session, shortcode: str
) -> Result[dict[str, ControlledVocabularyHandle], NotFound]:
    """
    Read the handles of all controlled vocabularies of the project, by name. Needs no right.
    The name is optional on the server. The input cannot refer to a vocabulary without a name.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    path = f"/admin/lists?projectShortcode={quote(shortcode, safe='')}"
    answer = known_answer(call(session, "GET", path), *ABSENT)
    if not answer.ok:
        return Failure(NotFound(context=ProjectContext(shortcode=shortcode)))
    return Success(
        {
            name: ControlledVocabularyHandle(server=session.server, shortcode=shortcode, name=name, iri=x.text("id"))
            for x in answer.json().objects("lists")
            if (name := x.optional_text("name")) is not None
        }
    )


def read_nodes(
    session: Session, shortcode: str, vocabulary_name: str, *, vocabulary: ControlledVocabularyHandle | None = None
) -> Result[NodesOnServer, NotFound]:
    """
    Read the handles and the order of all nodes of the controlled vocabulary, at all levels. Needs no right.

    Raises:
        UnexpectedStatusError: The primitive does not expect the status.
    """
    if vocabulary and (vocabulary.server, vocabulary.shortcode, vocabulary.name) == (
        session.server,
        shortcode,
        vocabulary_name,
    ):
        handle = vocabulary
    else:
        found = read_controlled_vocabulary(session, shortcode, vocabulary_name)
        if isinstance(found, Failure):
            return found
        handle = found.value
    answer = known_answer(call(session, "GET", _item_path(handle.iri)), *ABSENT)
    if not answer.ok:
        return Failure(NotFound(context=ControlledVocabularyContext(controlled_vocabulary=vocabulary_name)))
    nodes = answer.json().objects("list", "children")
    return Success(NodesOnServer(children=dict(_children(nodes, handle, parent=handle))))


def _children(
    nodes: tuple[JsonObject, ...],
    vocabulary: ControlledVocabularyHandle,
    *,
    parent: ControlledVocabularyHandle | NodeHandle,
) -> Iterator[tuple[str, Siblings]]:
    """
    The IRI of the parent with the nodes directly below it, then the same for each of these nodes.

    The name of a node is optional on the server. The input cannot refer to a node without a name.
    Thus such a node has no handle, and this leaves out all nodes below it.
    """
    handles = tuple(_node_handle(x, vocabulary, parent=parent) for x in nodes)
    yield parent.iri, Siblings(nodes=handles)
    for node, handle in zip(nodes, handles, strict=True):
        if handle:
            yield from _children(node.optional_objects("children"), vocabulary, parent=handle)


def _node_handle(
    node: JsonObject, vocabulary: ControlledVocabularyHandle, *, parent: ControlledVocabularyHandle | NodeHandle
) -> NodeHandle | None:
    if (name := node.optional_text("name")) is None:
        return None
    return NodeHandle(
        server=vocabulary.server,
        shortcode=vocabulary.shortcode,
        vocabulary_name=vocabulary.name,
        parent=parent.name if isinstance(parent, NodeHandle) else None,
        name=name,
        iri=node.text("id"),
    )


def _parent_iri(
    session: Session, shortcode: str, node: NodeDefinition, parent: ControlledVocabularyHandle | NodeHandle | None
) -> Result[str, NotFound]:
    """The IRI of the handle that the caller passed. Search the parent if the handle is of another item."""
    if parent and (parent.server, parent.shortcode) == (session.server, shortcode) and parent.is_parent_of(node):
        return Success(parent.iri)
    if node.parent is None:
        vocabulary = read_controlled_vocabulary(session, shortcode, node.vocabulary_name)
        return vocabulary if isinstance(vocabulary, Failure) else Success(vocabulary.value.iri)
    nodes = read_nodes(session, shortcode, node.vocabulary_name)
    if isinstance(nodes, Failure):
        return nodes
    for candidate in nodes.value.handles:
        if candidate.is_parent_of(node):
            return Success(candidate.iri)
    return Failure(NotFound(context=node.parent_context()))


def _item_path(iri: str) -> str:
    return f"/admin/lists/{quote(iri, safe='')}"


def _texts(text: Label | Comment) -> list[dict[str, str]]:
    return [{"language": language, "value": value} for language, value in asdict(text).items() if value is not None]
