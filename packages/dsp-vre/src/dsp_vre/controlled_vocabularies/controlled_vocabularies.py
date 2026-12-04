"""Controlled vocabularies: their factories and the operation. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
    from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabularyNode
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels


def controlled_vocabulary(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    nodes: Sequence[ControlledVocabularyNode],
) -> ControlledVocabulary:
    """Build a controlled vocabulary."""
    raise NotImplementedError


def node(
    *,
    name: str,
    labels: Labels,
    comments: Comments | None = None,
    nodes: Sequence[ControlledVocabularyNode] = (),
) -> ControlledVocabularyNode:
    """Build a node of a controlled vocabulary."""
    raise NotImplementedError


def add_controlled_vocabulary(
    session: Session, *, shortcode: str, controlled_vocabularies: ControlledVocabulary | Sequence[ControlledVocabulary]
) -> Result:
    """Add one or more controlled vocabularies to the project."""
    raise NotImplementedError
