# Data Model

A data model holds classes and properties.
A class has cardinalities: each cardinality says how many values of a property a resource of the class has.
See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Names and References

A class or a property has a name and the name of its data model.
[`ClassName`][dsp_vre._models.names.ClassName] and [`PropertyName`][dsp_vre._models.names.PropertyName] hold both. Other
items use these names to refer to a class or a property.
`names` binds the name of a data model, for short names.
The factories of a data model, a class and a property take the bound name as the first parameter:

```python
{% include "../examples/data_model_names.py" %}
```

A class or a property can refer to an item of another data model of the project.
The other data model can be in the input or on the server.

The references to other items are:

- [`ControlledVocabularyRef`][dsp_vre._models.refs.ControlledVocabularyRef]: a controlled vocabulary of the project, for
  [`controlled_vocabulary_property`][dsp_vre._data_model.properties.controlled_vocabulary_property].
- [`ExternalIri`][dsp_vre._models.refs.ExternalIri]: a class or a property of an external ontology, for
  `external_mappings`.

::: dsp_vre._names

::: dsp_vre._refs

### Data Models

`data_model` builds a data model.

::: dsp_vre._data_model.data_models

### Classes

Each class factory gives the class a different super-class of `knora-api`.
The super-class sets the type of file that a resource of the class has:

| Factory                                                                            | Super-class                 | File               |
| ---------------------------------------------------------------------------------- | --------------------------- | ------------------ |
| [`plain_class`][dsp_vre._data_model.classes.plain_class]                           | `Resource`                  | none               |
| [`image_class`][dsp_vre._data_model.classes.image_class]                           | `StillImageRepresentation`  | image              |
| [`video_class`][dsp_vre._data_model.classes.video_class]                           | `MovingImageRepresentation` | video              |
| [`audio_class`][dsp_vre._data_model.classes.audio_class]                           | `AudioRepresentation`       | audio              |
| [`document_class`][dsp_vre._data_model.classes.document_class]                     | `DocumentRepresentation`    | document           |
| [`text_class`][dsp_vre._data_model.classes.text_class]                             | `TextRepresentation`        | text               |
| [`compressed_archive_class`][dsp_vre._data_model.classes.compressed_archive_class] | `ArchiveRepresentation`     | compressed archive |

`project_super_classes` replaces the super-class of `knora-api` with classes of the project.

::: dsp_vre._data_model.classes

### Properties

Each property factory sets the type of value of the property.
[`link_property`][dsp_vre._data_model.properties.link_property] and
[`link_to_class_with_file_property`][dsp_vre._data_model.properties.link_to_class_with_file_property] take an optional
`target_restriction`: the class of the linked resource.
[`controlled_vocabulary_property`][dsp_vre._data_model.properties.controlled_vocabulary_property] takes the controlled
vocabulary of its values.

::: dsp_vre._data_model.properties

### Compound Objects

An image class can be part of a compound object, for example a page of a book.
[`part_of(target=...)`][dsp_vre._data_model.compound_objects.part_of] builds the setting. Give it to the image class as
`part_of`.
The target is a plain class. [`add_data_model`][dsp_vre._data_model.operations.add_data_model] adds the cardinalities of
`isPartOf` and `seqnum` to the image class.
[`is_part_of_property`][dsp_vre._data_model.compound_objects.is_part_of_property] and
[`seqnum_property`][dsp_vre._data_model.compound_objects.seqnum_property] build custom properties.
Use them only in `part_of`, when you want your own names for the link and for the order of the images.
They are not standalone properties: [`add_data_model`][dsp_vre._data_model.operations.add_data_model] does not take them
in `properties`.

::: dsp_vre._data_model.compound_objects

### Cardinalities

Each cardinality factory sets the number of values:
[`zero_or_one_cardinality`][dsp_vre._data_model.cardinalities.zero_or_one_cardinality],
[`one_cardinality`][dsp_vre._data_model.cardinalities.one_cardinality],
[`zero_or_more_cardinality`][dsp_vre._data_model.cardinalities.zero_or_more_cardinality],
[`one_or_more_cardinality`][dsp_vre._data_model.cardinalities.one_or_more_cardinality].
The order in the list of the class is the order in the user interface.

::: dsp_vre._data_model.cardinalities

## Server Operations

::: dsp_vre._data_model.operations

## Dataclasses

::: dsp_vre._models.names

::: dsp_vre._models.refs

::: dsp_vre._data_model.models.data_model

::: dsp_vre._data_model.models.classes

::: dsp_vre._data_model.models.properties

::: dsp_vre._data_model.models.cardinality
