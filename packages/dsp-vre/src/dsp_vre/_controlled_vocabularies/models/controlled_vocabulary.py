"""Controlled vocabularies and their nodes."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from dsp_vre._models import _formats
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.contexts import ControlledVocabularyContext
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import validate_label_and_comment


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyNode:
    """
    A node of a controlled vocabulary. Build it with `node`.

    Attributes:
        name: Unique in the project. No other node and no controlled vocabulary of the project can have this name.
        label: The label of the node.
        comment: `None` if the node has no comment.
        nodes: The sub-nodes. A sub-node can have sub-nodes, to any depth.
    """

    name: str
    label: Label
    comment: Comment | None = None
    nodes: tuple[ControlledVocabularyNode, ...] = ()

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, str, "name"),
            type_error(self.label, Label, "label"),
            type_error(self.comment, Comment | None, "comment"),
            tuple_type_error(self.nodes, ControlledVocabularyNode, "nodes"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> NodeContext:
        """
        The context of this object.

        Returns:
            The context of the node in a problem or a result.
        """
        return NodeContext(node=self.name)

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the node and its sub-nodes. The check finds empty names and problems of the label and the comment.

        Returns:
            The problems of the node. Empty if the node is valid.
        """
        context = self.as_context()
        own_problems = _formats.empty_problems(self.name, "name", context) + validate_label_and_comment(
            self.label, self.comment, context
        )
        return own_problems + _validate_nodes(self.nodes)


@dataclass(frozen=True, kw_only=True)
class ControlledVocabulary:
    """
    A tree of nodes. Build it with `controlled_vocabulary`. Write it with
    [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies].

    Attributes:
        name: Unique in the project. A property refers to the controlled vocabulary by this name.
        label: The label of the controlled vocabulary.
        comment: Required for a controlled vocabulary. A node does not require a comment.
        nodes: The top-level nodes.
    """

    name: str
    label: Label
    comment: Comment
    nodes: tuple[ControlledVocabularyNode, ...]

    def __post_init__(self) -> None:
        errors = [
            type_error(self.name, str, "name"),
            type_error(self.label, Label, "label"),
            type_error(self.comment, Comment, "comment"),
            tuple_type_error(self.nodes, ControlledVocabularyNode, "nodes"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ControlledVocabularyContext:
        """
        The context of this object.

        Returns:
            The context of the controlled vocabulary in a problem or a result.
        """
        return ControlledVocabularyContext(controlled_vocabulary=self.name)

    def node_names(self) -> frozenset[str]:
        """
        Collect the names of all nodes in the tree.

        Returns:
            The names of the nodes, at all levels.
        """
        return frozenset(_node_names(self.nodes))

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the controlled vocabulary and all its nodes.

        The check finds a node name that occurs more than once in this controlled vocabulary.
        [`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies]
        also finds a name that two controlled vocabularies of the input share.

        Returns:
            The problems of the controlled vocabulary. Empty if the controlled vocabulary is valid.
        """
        context = self.as_context()
        own_problems = _formats.empty_problems(self.name, "name", context) + validate_label_and_comment(
            self.label, self.comment, context
        )
        return own_problems + _validate_nodes(self.nodes) + _duplicate_node_names(self.nodes, context)


def _validate_nodes(nodes: tuple[ControlledVocabularyNode, ...]) -> tuple[ProblemDetails, ...]:
    return tuple(problem for node in nodes for problem in node.validate())


def _duplicate_node_names(
    nodes: tuple[ControlledVocabularyNode, ...], context: ControlledVocabularyContext
) -> tuple[ProblemDetails, ...]:
    """One problem for each node name that occurs more than once in the tree."""
    counts = Counter(_node_names(nodes))
    return tuple(
        ProblemDetails(detail=DuplicateName(name=name), context=context) for name, count in counts.items() if count > 1
    )


def _node_names(nodes: tuple[ControlledVocabularyNode, ...]) -> list[str]:
    """The names of the nodes and of all their sub-nodes, depth first."""
    return [name for node in nodes for name in [node.name, *_node_names(node.nodes)]]
