# Controlled Vocabularies

A controlled vocabulary is a tree of nodes. A property of
[`controlled_vocabulary_property`][dsp_vre.vre_data_model.controlled_vocabulary_property] takes one node as
value.
The property refers to the controlled vocabulary with
[`controlled_vocabulary_ref(name=...)`][dsp_vre.vre_data_model.controlled_vocabulary_ref].
See the [example](workflows/set-up-project.md#example).

## Factory Functions

A node can hold other nodes. The name of a node must be unique in the project.

::: dsp_vre.vre_controlled_vocabularies.controlled_vocabulary

::: dsp_vre.vre_controlled_vocabularies.node

## Server Operations

::: dsp_vre.vre_controlled_vocabularies.add_controlled_vocabulary

## Dataclasses

::: dsp_vre.vre_controlled_vocabularies.ControlledVocabularyNode

::: dsp_vre.vre_controlled_vocabularies.ControlledVocabulary
