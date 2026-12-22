"""The controlled vocabularies and the nodes on the server, which the write of a node needs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping
    from collections.abc import Sequence

    from dsp_vre._controlled_vocabularies.models.definitions import NodeDefinition


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyHandle:
    """
    The known value of one controlled vocabulary: a top-level node takes it.
    `server` and `shortcode` say where the IRI is valid.
    """

    server: str
    shortcode: str
    name: str
    iri: str

    def is_parent_of(self, node: NodeDefinition) -> bool:
        return node.parent is None and self.name == node.vocabulary_name


@dataclass(frozen=True, kw_only=True)
class NodeHandle:
    """
    The known value of one node: a sub-node takes it.
    `parent` is the name of the node above it. `None` for a top-level node.
    `server` and `shortcode` say where the IRI is valid.
    """

    server: str
    shortcode: str
    vocabulary_name: str
    parent: str | None
    name: str
    iri: str

    def is_parent_of(self, node: NodeDefinition) -> bool:
        return (self.vocabulary_name, self.name) == (node.vocabulary_name, node.parent)


@dataclass(frozen=True, kw_only=True)
class Siblings:
    """
    All nodes directly below one parent, in the order of the server.
    A node without a name is `None`, because such a node also has a position.
    """

    nodes: tuple[NodeHandle | None, ...] = ()

    def find(self, name: str) -> NodeHandle | None:
        return next((x for x in self.nodes if x and x.name == name), None)

    def position_after(self, preceding: Sequence[str]) -> int:
        """The position directly after the last name of `preceding` that is on the server. 0 if none is there."""
        names = [x and x.name for x in self.nodes]
        return next((names.index(x) + 1 for x in reversed(preceding) if x in names), 0)

    def insert(self, node: NodeHandle, position: int) -> Siblings:
        return Siblings(nodes=(*self.nodes[:position], node, *self.nodes[position:]))


@dataclass(frozen=True, kw_only=True)
class NodesOnServer:
    """
    All nodes of one controlled vocabulary. `children` has the IRI of the vocabulary and of each node as a key.
    The key is not the name, because an old vocabulary can have the same name below several parents.
    """

    children: Mapping[str, Siblings]

    @property
    def handles(self) -> tuple[NodeHandle, ...]:
        return tuple(node for siblings in self.children.values() for node in siblings.nodes if node)

    def below(self, parent_iri: str) -> Siblings:
        return self.children.get(parent_iri, Siblings())
