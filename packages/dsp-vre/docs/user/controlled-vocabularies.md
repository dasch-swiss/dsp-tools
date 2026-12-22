# Controlled Vocabularies

A controlled vocabulary is a tree of nodes. A property of
[`controlled_vocabulary_property`][dsp_vre.vre_data_model.controlled_vocabulary_property] takes one node as
value.
The property refers to the controlled vocabulary with
[`controlled_vocabulary_ref(name=...)`][dsp_vre.vre_data_model.controlled_vocabulary_ref].
See the [example](workflows/set-up-project.md#example).

## Factory Functions

A node can hold other nodes. The name of each controlled vocabulary and of each node must be unique in the project.

::: dsp_vre.vre_controlled_vocabularies.controlled_vocabulary

::: dsp_vre.vre_controlled_vocabularies.node

## Server Operations

To add nodes to a controlled vocabulary on the server, call
[`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies]
with the complete tree. It writes only the nodes that are missing.

A new node comes directly after the nearest sibling before it in the input that the server has. If the server has none
of them, the new node is the first sibling. Thus you can insert a node between two nodes of the input.

!!! attention

    The operation does not move a node that exists. If you change the order of these nodes in the input, the order on
    the server stays the same. If you move a node to another parent in the input, its entry is
    [`Rejected`][dsp_vre.vre_results.Rejected].

::: dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies

## Dataclasses

::: dsp_vre.vre_controlled_vocabularies.ControlledVocabularyNode

::: dsp_vre.vre_controlled_vocabularies.ControlledVocabulary

::: dsp_vre.vre_controlled_vocabularies.ControlledVocabularyProblem
