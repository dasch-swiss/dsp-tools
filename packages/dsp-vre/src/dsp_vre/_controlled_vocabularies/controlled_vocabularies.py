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
    Build a controlled vocabulary for
    [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies].

    Args:
        name: Unique in the project. A property refers to the controlled vocabulary by this name,
            with [`controlled_vocabulary_ref(name=...)`][dsp_vre.vre_data_model.controlled_vocabulary_ref].
        label: The label of the controlled vocabulary.
        comment: Required for a controlled vocabulary. A node does not require a comment.
        nodes: The top-level nodes. Build them with `node`.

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
        name: Unique in the project. No other node and no controlled vocabulary of the project can have this name.
        label: The label of the node.
        comment: `None` gives a node without a comment.
        nodes: The sub-nodes. A sub-node can have sub-nodes, to any depth.

    Returns:
        The node.
    """
    return ControlledVocabularyNode(name=name, label=label, comment=comment, nodes=to_tuple(nodes, "nodes"))
