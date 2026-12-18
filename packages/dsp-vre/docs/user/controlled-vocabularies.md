# Controlled Vocabularies

A controlled vocabulary is a tree of nodes. A property of
[`controlled_vocabulary_property`][dsp_vre._data_model.properties.controlled_vocabulary_property] takes one node as
value.
The property refers to the controlled vocabulary with
[`controlled_vocabulary_ref(name=...)`][dsp_vre._refs.controlled_vocabulary_ref].
See the [example](workflows/set-up-project.md#example).

## Factory Functions

A node can hold other nodes. The name of a node must be unique in the project.

::: dsp_vre._controlled_vocabularies.controlled_vocabularies

## Server Operations

::: dsp_vre._controlled_vocabularies.operations

## Dataclasses

::: dsp_vre._controlled_vocabularies.models.controlled_vocabulary
