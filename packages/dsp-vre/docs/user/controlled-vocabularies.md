# Controlled Vocabularies

A controlled vocabulary is a tree of nodes. A property of the type `controlled_vocabulary` takes one node as value.
The property refers to the controlled vocabulary with `controlled_vocabulary_ref(name=...)`.
See the [example](workflows/set-up-project.md#example).

A node can hold other nodes. The name of a node must be unique in the project.

!!! note "Planned"

    `controlled_vocabularies.add_controlled_vocabulary` adds controlled vocabularies to a project.
    It is not implemented yet. Use [`add_to_project`](workflows/set-up-project.md).

## Reference

::: dsp_vre.controlled_vocabularies.controlled_vocabularies
    options:
        filters: ["!^_", "!^add_controlled_vocabulary$"]

### Dataclasses

::: dsp_vre.controlled_vocabularies.models.controlled_vocabulary
    options:
        heading_level: 4
