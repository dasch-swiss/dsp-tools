# Controlled Vocabularies

The operation is in `_controlled_vocabularies/operations.py`, the primitives in
`_controlled_vocabularies/primitives.py`.

[`create_or_skip_controlled_vocabularies`][dsp_vre.vre_controlled_vocabularies.create_or_skip_controlled_vocabularies]
reads the project, then has one step for each controlled vocabulary and one for each node. This is the plan of one
controlled vocabulary with two levels of nodes:

```mermaid
---
title: Plan of a controlled vocabulary
---
flowchart LR
    vocabulary[create_controlled_vocabulary<br/>read_nodes, only if it exists]
    warm[create_node<br/>warm]
    cold[create_node<br/>cold]
    red[create_node<br/>red]
    vocabulary --> warm
    vocabulary --> cold
    warm --> red
```

An arrow goes from a step to a step that needs it. A step needs only its direct parent.
`run_steps` runs the tree depth first: `warm`, `red`, `cold`.

A primitive takes one item without the items below it: a `ControlledVocabularyDefinition` or a `NodeDefinition`.
The `NodeDefinition` also names the place in the tree: the controlled vocabulary and the parent node.

## Known Values

The request that creates a node needs the IRI of its parent.
Thus each step keeps the handle of its item as a known value: a `ControlledVocabularyHandle` or a `NodeHandle`.

If the controlled vocabulary exists, its step reads all its nodes in one request and keeps them as `NodesOnServer`.
The step of each item that exists also keeps its `Siblings`: the nodes directly below the item, in the order of the
server.
The step of a node finds its node in the `Siblings` of its parent. Then it sends no request, and its entry is
[`Existing`][dsp_vre.vre_results.Existing].

## The Position of a New Node

A new node comes directly after the nearest sibling before it in the input that the server has, or first if there is
none. The step decides this when it runs, because a sibling that failed is not on the server:

- `Siblings.position_after` finds the position. A parent without `Siblings` is new, thus it has no nodes.
- After the write, the step keeps the `Siblings` with the new node.

This needs no additional request. There is one exception: if another client creates the node during the run, the step
reads the nodes again, because the known values are out of date.

If another client adds or deletes a sibling during the run, the step does not know it. The new node can then have
another position. If the position is higher than the number of siblings, the node is
[`Rejected`][dsp_vre.vre_results.Rejected], and a second call creates it.

## The Behaviour of the Server

As of December 2026, DSP-API has these rules:

- It has one namespace for the names of all controlled vocabularies and nodes of a project.
  It refuses a name that is in use, also at another place.
  The primitive then reads the nodes to find out if the node is at the place of the input. If not, the problem is
  [`Rejected`][dsp_vre.vre_results.Rejected].
- The position of a node counts from 0. If a request creates a node at a position, the server moves each sibling
  from this position on by one. It appends the node if the request has no position or the position -1.
  It refuses a position that is higher than the number of siblings.
- It updates each sibling that it moves on its own. Thus a node that comes before many siblings takes longer.
  If the server stops between two of these updates, the positions have a gap. Then the order can be different from
  the rule above, also for the siblings that exist.
- It creates one node in one request. A controlled vocabulary with many nodes needs many requests.
