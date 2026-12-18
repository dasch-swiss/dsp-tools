"""Controlled vocabularies: their factories."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre._controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label


def controlled_vocabulary(
    *,
    name: str,
    label: Label,
    comment: Comment,
    nodes: Sequence[ControlledVocabularyNode],
) -> ControlledVocabulary:
    """
    Build a controlled vocabulary.

    Args:
        name: The name of the controlled vocabulary in its project.
        label: The label of the controlled vocabulary.
        comment: The comment of the controlled vocabulary.
        nodes: The top-level nodes of the controlled vocabulary.

    Returns:
        The controlled vocabulary.
    """
    return ControlledVocabulary(name=name, label=label, comment=comment, nodes=to_tuple(nodes, "nodes"))


def node(
    *,
    name: str,
    label: Label,
    comment: Comment | None = None,
    nodes: Sequence[ControlledVocabularyNode] = (),
) -> ControlledVocabularyNode:
    """
    Build a node of a controlled vocabulary.

    Args:
        name: The name of the node. It must be unique in its controlled vocabulary.
        label: The label of the node.
        comment: The comment of the node.
        nodes: The sub-nodes of the node.

    Returns:
        The node.
    """
    return ControlledVocabularyNode(name=name, label=label, comment=comment, nodes=to_tuple(nodes, "nodes"))
