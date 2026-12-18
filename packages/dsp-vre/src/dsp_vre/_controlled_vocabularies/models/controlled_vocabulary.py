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
from dsp_vre._models.problem_types import ControlledVocabularyInputProblem
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import validate_label_and_comment


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyNode:
    """
    A node of a controlled vocabulary. Its sub-nodes make a tree with many levels.

    Attributes:
        name: The name of the node. It must be unique in its controlled vocabulary.
        label: The label of the node.
        comment: The comment of the node.
        nodes: The sub-nodes of the node.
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

    def validate(self) -> tuple[ProblemDetails[ControlledVocabularyInputProblem], ...]:
        """
        Check the node.

        The problems of this node, then the problems of its sub-nodes.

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
    A tree of nodes. The JSON project file calls it a list. DSP-API requires its comment.

    Attributes:
        name: The name of the controlled vocabulary in its project.
        label: The label of the controlled vocabulary.
        comment: The comment of the controlled vocabulary.
        nodes: The top-level nodes of the controlled vocabulary.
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

    def validate(self) -> tuple[ProblemDetails[ControlledVocabularyInputProblem], ...]:
        """
        Check the controlled vocabulary.

        The problems of the vocabulary, of all nodes in the tree and of node names that occur more than once.

        Returns:
            The problems of the controlled vocabulary. Empty if the controlled vocabulary is valid.
        """
        context = self.as_context()
        own_problems = _formats.empty_problems(self.name, "name", context) + validate_label_and_comment(
            self.label, self.comment, context
        )
        return own_problems + _validate_nodes(self.nodes) + _duplicate_node_names(self.nodes, context)


def _validate_nodes(
    nodes: tuple[ControlledVocabularyNode, ...],
) -> tuple[ProblemDetails[ControlledVocabularyInputProblem], ...]:
    return tuple(problem for node in nodes for problem in node.validate())


def _duplicate_node_names(
    nodes: tuple[ControlledVocabularyNode, ...], context: ControlledVocabularyContext
) -> tuple[ProblemDetails[ControlledVocabularyInputProblem], ...]:
    """One problem for each node name that occurs more than once in the tree."""
    counts = Counter(_node_names(nodes))
    return tuple(
        ProblemDetails(detail=DuplicateName(name=name), context=context) for name, count in counts.items() if count > 1
    )


def _node_names(nodes: tuple[ControlledVocabularyNode, ...]) -> list[str]:
    """The names of the nodes and of all their sub-nodes, depth first."""
    return [name for node in nodes for name in [node.name, *_node_names(node.nodes)]]
