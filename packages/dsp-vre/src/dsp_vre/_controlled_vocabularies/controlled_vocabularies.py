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
