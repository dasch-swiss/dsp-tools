# Data Model

The class, property and cardinality steps use `_new_items`: they write only the items of a data model that the
server accepted, and that are not on the server.

## Data Models

```mermaid
---
title: Data models
---
stateDiagram-v2
    state "DataModel" as d_pub
    state "ParsedOntology" as d_parsed
    state "JSON-LD" as d_req
    state "ProjectIriLookup" as d_out
    d_pub --> d_parsed: ontologies
    d_parsed --> d_req: serialise_ontology_graph_for_request
    d_req --> d_out: create_new_ontologies
```

## Classes

```mermaid
---
title: Classes
---
stateDiagram-v2
    state "ResourceClass" as c_pub
    state "ParsedClass" as c_parsed
    state "rdflib Graph" as c_graph
    state "JSON-LD" as c_req
    state "CreatedIriCollection" as c_out
    c_pub --> c_parsed: parsed_class
    c_parsed --> c_graph
    c_graph --> c_req: serialise_class_graph_for_request
    c_req --> c_out: create_all_classes
```

## Properties

```mermaid
---
title: Properties
---
stateDiagram-v2
    state "Property<br/>part_of of ImageClass" as pr_pub
    state "ParsedProperty" as pr_parsed
    state "rdflib Graph" as pr_graph
    state "JSON-LD" as pr_req
    state "CreatedIriCollection" as pr_out
    pr_pub --> pr_parsed: parsed_property<br/>part_of_properties
    pr_parsed --> pr_graph: list IRI from ListNameToIriLookup
    pr_graph --> pr_req: serialise_property_graph_for_request
    pr_req --> pr_out: create_all_properties
```

## Cardinalities

```mermaid
---
title: Cardinalities
---
stateDiagram-v2
    state "ResourceClass.cardinalities<br/>ResourceClass.part_of" as ca_pub
    state "ParsedOntology with<br/>ParsedClassCardinalities" as ca_parsed
    state "rdflib Graph" as ca_graph
    state "JSON-LD" as ca_req
    ca_pub --> ca_parsed: cardinalities_by_data_model
    ca_parsed --> ca_graph
    ca_graph --> ca_req: serialise_cardinality_graph_for_request
    ca_req --> [*]: add_all_cardinalities
```

## Conversions of `to_parsed`

| Public value                                                                                         | Server value                                                                                                                                         |
| ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`ClassName`][dsp_vre._models.names.ClassName], [`PropertyName`][dsp_vre._models.names.PropertyName] | `http://<server>/ontology/<shortcode>/<data_model>/v2#<name>` (`ProjectIris.name`)                                                                   |
| `DataModel.name`                                                                                     | The same IRI without `#<name>` (`ProjectIris.data_model`)                                                                                            |
| Factory of the class, for example [`image_class`][dsp_vre._data_model.classes.image_class]           | Super-class of `knora-api`, for example `StillImageRepresentation`. `project_super_classes` replace it.                                              |
| Factory of the property                                                                              | Super-property, object type and GUI element (`_VALUE_PROPERTIES`, `_knora_super_object_and_gui`)                                                     |
| [`ControlledVocabularyRef`][dsp_vre._models.refs.ControlledVocabularyRef]                            | `node_name` of the `ParsedProperty`. `create_all_properties` resolves it with `ListNameToIriLookup`.                                                 |
| [`CardinalityNumber`][dsp_vre._data_model.models.cardinality.CardinalityNumber]                      | [`Cardinality`][dsp_vre._data_model.models.cardinality.Cardinality] (`C_0_1`, `C_1`, `C_0_N`, `C_1_N`). The position in the list is the `gui_order`. |
| `part_of` of an image class                                                                          | Cardinalities `C_1` of `isPartOf` and `seqnum`, after the other cardinalities                                                                        |
