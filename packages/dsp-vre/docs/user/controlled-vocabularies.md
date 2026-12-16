# Controlled Vocabularies

A controlled vocabulary is a tree of nodes. A property of `controlled_vocabulary_property` takes one node as value.
The property refers to the controlled vocabulary with `controlled_vocabulary_ref(name=...)`.
See the [example](workflows/set-up-project.md#example).

## Build the Input

A node can hold other nodes. The name of a node must be unique in the project.

::: dsp_vre._controlled_vocabularies.controlled_vocabularies

## Server Operations

`add_controlled_vocabulary` writes controlled vocabularies to a project.
A vocabulary whose name is in the project exists. The result lists it in `skipped`. Its nodes are not compared.

::: dsp_vre._controlled_vocabularies.operations

## Dataclasses

::: dsp_vre._controlled_vocabularies.models.controlled_vocabulary
