# Data Model

The operation is in `_data_model/operations.py`, the primitives are in the package `_data_model/primitives/`.

[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] first reads the project: its data models
(`read_data_models`), its visibilities (`read_visibilities`), and its controlled vocabularies if a property of the input
needs one. The validation resolves the references with these items.
`_data_model/validation.py` joins `validate()` of each item,
the checks across the items (`check_complete_input`) and the features that no primitive writes (`unsupported_problems`).
This is the plan for one class with one property:

```mermaid
---
title: Plan of a data model
---
flowchart LR
    model[create_data_model]
    cls[create_class]
    prop[create_property]
    cardinality[add_cardinality]
    clsvis[add_visibility<br/>of the class and of its files]
    propvis[add_visibility<br/>of the property]
    model --> cls
    model --> prop
    cls --> cardinality
    prop --> cardinality
    cls --> clsvis
    prop --> propvis
```

An arrow goes from a step to a step that needs it.
A class also needs its super-classes. A property also needs its super-properties, its subject class and the class that
it links to. No step needs a visibility.

A primitive takes one item without the items below it: a `ClassDefinition`, a `PropertyDefinition`,
a `CardinalityDefinition` or a `VisibilityDefinition`.
The custom properties of [`part_of(target=...)`][dsp_vre.vre_data_model.part_of] are steps of their own. Several classes
can share them. The two cardinalities of [`part_of(target=...)`][dsp_vre.vre_data_model.part_of] come last in the class.

## Items That Exist

The step of an item that the first read found sends no request, and its entry is
[`Existing`][dsp_vre.vre_results.Existing].
A cardinality exists if the class itself has the property. An inherited property does not count.
The missing cardinalities of a class that exists get the display positions after its own properties.

A visibility is the only part that the operation compares: another visibility on the server is
[`VisibilityMismatch`][dsp_vre.vre_results.VisibilityMismatch]. A public item has a step only in this case.
Only a project admin can read the visibilities. Without the right, the operation has no visibilities to compare.

## The Version of a Data Model

Each write into a data model needs the date of its last change, and the answer holds the next date.
`DataModelVersion` holds the date. The success of each of these primitives has the next version, and the operation keeps
it as a known value. Without a version, a primitive reads it.
After a failure, the operation drops the known value, thus the next write reads the version again.

If another client changed the data model, the server refuses the write. The primitive then reads the data models:
the problem is [`AlreadyExists`][dsp_vre.vre_results.AlreadyExists] or [`NotFound`][dsp_vre.vre_results.NotFound] if the
other client caused it, and else [`Conflict`][dsp_vre.vre_results.Conflict]. The primitive does not send the write
again.

## The Behaviour of the Server

As of December 2026, DSP-API has these rules:

- It checks the right of the user first. An invalid label of a class or a property goes before an old date.
- It has no error code for an old date. The primitive finds it by the message.
- It answers 500 if an item refers to a data model that does not exist. The primitive then looks for the missing item.
- It accepts a visibility for a class or a property that does not exist. Thus the step of a visibility needs its item.
- It shows a property without a display position before all others. Thus `add_cardinality` always sends a position.

## Conversions of `to_parsed`

| Public value                                                                                           | Server value                                                                                            |
| ------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- |
| [`ClassName`][dsp_vre.vre_data_model.ClassName], [`PropertyName`][dsp_vre.vre_data_model.PropertyName] | `http://<server>/ontology/<shortcode>/<data_model>/v2#<name>` (`ProjectIris.name`)                      |
| `DataModel.name`                                                                                       | The same IRI without `#<name>` (`ProjectIris.data_model`)                                               |
| Factory of the class, for example [`image_class`][dsp_vre.vre_data_model.image_class]                  | Super-class of `knora-api`, for example `StillImageRepresentation`. `project_super_classes` replace it. |
| Factory of the property                                                                                | Super-property, object type and GUI element (`_VALUE_PROPERTIES`, `_knora_super_object_and_gui`)        |
| [`ControlledVocabularyRef`][dsp_vre.vre_data_model.ControlledVocabularyRef]                            | The IRI in the `ControlledVocabularyHandle` that `create_property` gets or reads                        |
| [`CardinalityNumber`][dsp_vre.vre_data_model.CardinalityNumber]                                        | `C_0_1`, `C_1`, `C_0_N` or `C_1_N`. The display position is the `gui_order`.                            |
| `part_of` of an image class                                                                            | Cardinalities `C_1` of `isPartOf` and `seqnum`, after the other cardinalities                           |
