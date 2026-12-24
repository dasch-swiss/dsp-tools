"""One controlled vocabulary or one node without its sub-nodes: the part of the tree that has its own write."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import NodeContext

if TYPE_CHECKING:
    from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
    from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyDefinition:
    """A controlled vocabulary without its nodes."""

    name: str
    label: Label
    comment: Comment

    @classmethod
    def from_controlled_vocabulary(cls, vocabulary: ControlledVocabulary) -> ControlledVocabularyDefinition:
        return cls(name=vocabulary.name, label=vocabulary.label, comment=vocabulary.comment)

    def as_context(self) -> ControlledVocabularyContext:
        return ControlledVocabularyContext(controlled_vocabulary=self.name)


@dataclass(frozen=True, kw_only=True)
class NodeDefinition:
    """
    A node without its sub-nodes, and its place in the tree.
    `parent` is the name of the node above it. `None` for a top-level node.
    """

    vocabulary_name: str
    parent: str | None
    name: str
    label: Label
    comment: Comment | None

    @classmethod
    def from_node(
        cls, node: ControlledVocabularyNode, *, vocabulary_name: str, parent: str | None = None
    ) -> NodeDefinition:
        return cls(
            vocabulary_name=vocabulary_name, parent=parent, name=node.name, label=node.label, comment=node.comment
        )

    def as_context(self) -> NodeContext:
        return NodeContext(node=self.name)

    def parent_context(self) -> ControlledVocabularyContext | NodeContext:
        if self.parent is None:
            return ControlledVocabularyContext(controlled_vocabulary=self.vocabulary_name)
        return NodeContext(node=self.parent)
