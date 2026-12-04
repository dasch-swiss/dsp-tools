from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.contexts import ControlledVocabularyContext
    from dsp_vre.models.contexts import NodeContext
    from dsp_vre.models.problems import ProblemDetails
    from dsp_vre.models.texts import Comments
    from dsp_vre.models.texts import Labels


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyNode:
    """A node of a controlled vocabulary. Its sub-nodes make a tree with many levels."""

    name: str
    labels: Labels
    comments: Comments | None = None
    nodes: tuple[ControlledVocabularyNode, ...] = ()

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> NodeContext:
        """The context of this object. The parent fields are `None`."""
        raise NotImplementedError

    def validate(self, parent: ControlledVocabularyContext | NodeContext | None = None) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError


@dataclass(frozen=True, kw_only=True)
class ControlledVocabulary:
    """A tree of nodes. The JSON project file calls it a list. DSP-API requires its comments."""

    name: str
    labels: Labels
    comments: Comments
    nodes: tuple[ControlledVocabularyNode, ...]

    def __post_init__(self) -> None:
        # raises TypeError if a field has a wrong Python type
        ...

    def as_context(self) -> ControlledVocabularyContext:
        """The context of this object."""
        raise NotImplementedError

    def validate(self) -> tuple[ProblemDetails, ...]:
        raise NotImplementedError
