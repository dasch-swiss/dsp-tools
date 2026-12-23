# Data Model

A data model holds classes and properties.
A class has cardinalities: each cardinality says how many values of a property a resource of the class has.
See the [example](workflows/set-up-project.md#example).

## Factory Functions

### Names and References

A class or a property has a name and the name of its data model.
[`ClassName`][dsp_vre.vre_data_model.ClassName] and [`PropertyName`][dsp_vre.vre_data_model.PropertyName] hold both.
Other
items use these names to refer to a class or a property.
`names` binds the name of a data model, for short names.
The factories of a data model, a class and a property take the bound name as the first parameter:

```python
{% include "../examples/data_model_names.py" %}
```

A class or a property can refer to an item of another data model of the project.
The other data model can be in the input or on the server.

The references to other items are:

- [`ControlledVocabularyRef`][dsp_vre.vre_data_model.ControlledVocabularyRef]: a controlled vocabulary of the project,
  for
  [`controlled_vocabulary_property`][dsp_vre.vre_data_model.controlled_vocabulary_property].
- [`ExternalIri`][dsp_vre.vre_data_model.ExternalIri]: a class or a property of an external ontology, for
  `external_mappings`.

::: dsp_vre.vre_data_model.names

::: dsp_vre.vre_data_model.class_name

::: dsp_vre.vre_data_model.property_name

::: dsp_vre.vre_data_model.controlled_vocabulary_ref

::: dsp_vre.vre_data_model.external_iri

### Data Models

`data_model` builds a data model.

::: dsp_vre.vre_data_model.data_model

### Classes

Each class factory gives the class a different super-class of `knora-api`.
The super-class sets the type of file that a resource of the class has:

| Factory                                                                       | Super-class                 | File               |
| ----------------------------------------------------------------------------- | --------------------------- | ------------------ |
| [`plain_class`][dsp_vre.vre_data_model.plain_class]                           | `Resource`                  | none               |
| [`image_class`][dsp_vre.vre_data_model.image_class]                           | `StillImageRepresentation`  | image              |
| [`video_class`][dsp_vre.vre_data_model.video_class]                           | `MovingImageRepresentation` | video              |
| [`audio_class`][dsp_vre.vre_data_model.audio_class]                           | `AudioRepresentation`       | audio              |
| [`document_class`][dsp_vre.vre_data_model.document_class]                     | `DocumentRepresentation`    | document           |
| [`text_class`][dsp_vre.vre_data_model.text_class]                             | `TextRepresentation`        | text               |
| [`compressed_archive_class`][dsp_vre.vre_data_model.compressed_archive_class] | `ArchiveRepresentation`     | compressed archive |

`project_super_classes` replaces the super-class of `knora-api` with classes of the project.

::: dsp_vre.vre_data_model.audio_class

::: dsp_vre.vre_data_model.compressed_archive_class

::: dsp_vre.vre_data_model.document_class

::: dsp_vre.vre_data_model.image_class

::: dsp_vre.vre_data_model.plain_class

::: dsp_vre.vre_data_model.text_class

::: dsp_vre.vre_data_model.video_class

### Properties

Each property factory sets the type of value of the property.
[`link_property`][dsp_vre.vre_data_model.link_property] and
[`link_to_class_with_file_property`][dsp_vre.vre_data_model.link_to_class_with_file_property] take an optional
`target_restriction`: the class of the linked resource.
[`controlled_vocabulary_property`][dsp_vre.vre_data_model.controlled_vocabulary_property] takes the controlled
vocabulary of its values.

::: dsp_vre.vre_data_model.boolean_property

::: dsp_vre.vre_data_model.color_property

::: dsp_vre.vre_data_model.comment_property

::: dsp_vre.vre_data_model.controlled_vocabulary_property

::: dsp_vre.vre_data_model.date_property

::: dsp_vre.vre_data_model.decimal_property

::: dsp_vre.vre_data_model.geolocation_property

::: dsp_vre.vre_data_model.geoname_property

::: dsp_vre.vre_data_model.integer_property

::: dsp_vre.vre_data_model.link_property

::: dsp_vre.vre_data_model.link_to_class_with_file_property

::: dsp_vre.vre_data_model.region_preview_property

::: dsp_vre.vre_data_model.text_formatted_property

::: dsp_vre.vre_data_model.text_multi_line_property

::: dsp_vre.vre_data_model.text_one_line_property

::: dsp_vre.vre_data_model.time_property

::: dsp_vre.vre_data_model.uri_property

### Compound Objects

An image class can be part of a compound object, for example a page of a book.
[`part_of(target=...)`][dsp_vre.vre_data_model.part_of] builds the setting. Give it to the image class as
`part_of`.
The target is a plain class.
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] adds the cardinalities of `isPartOf` and
`seqnum` to the image class.
[`is_part_of_property`][dsp_vre.vre_data_model.is_part_of_property] and
[`seqnum_property`][dsp_vre.vre_data_model.seqnum_property] build custom properties.
Use them only in `part_of`, when you want your own names for the link and for the order of the images.
They are not standalone properties:
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] does not take them in `properties`.

::: dsp_vre.vre_data_model.part_of

::: dsp_vre.vre_data_model.is_part_of_property

::: dsp_vre.vre_data_model.seqnum_property

### Cardinalities

Each cardinality factory sets the number of values:
[`zero_or_one_cardinality`][dsp_vre.vre_data_model.zero_or_one_cardinality],
[`one_cardinality`][dsp_vre.vre_data_model.one_cardinality],
[`zero_or_more_cardinality`][dsp_vre.vre_data_model.zero_or_more_cardinality],
[`one_or_more_cardinality`][dsp_vre.vre_data_model.one_or_more_cardinality].
The order in the list of the class is the order in the user interface.

::: dsp_vre.vre_data_model.zero_or_one_cardinality

::: dsp_vre.vre_data_model.one_cardinality

::: dsp_vre.vre_data_model.zero_or_more_cardinality

::: dsp_vre.vre_data_model.one_or_more_cardinality

## Server Operations

One operation writes the data models, the properties, the classes with their cardinalities, and the visibilities.
Another operation [validates](#validate-before-you-write) the same input and writes nothing.
Each write has its own entry in the report. The table shows the entries and the
[`Context`][dsp_vre.vre_results.Context] of each one:

| Write                                                         | `step` of the entry                                                  | An item that exists                                                    |
| ------------------------------------------------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| Data model                                                    | [`DataModelContext`][dsp_vre.vre_results.DataModelContext]           | [`Existing`][dsp_vre.vre_results.Existing]. Its new items are written. |
| Class                                                         | [`ClassName`][dsp_vre.vre_data_model.ClassName]                      | [`Existing`][dsp_vre.vre_results.Existing]. Its new parts are written. |
| Property                                                      | [`PropertyName`][dsp_vre.vre_data_model.PropertyName]                | [`Existing`][dsp_vre.vre_results.Existing]                             |
| Cardinality                                                   | [`CardinalityContext`][dsp_vre.vre_results.CardinalityContext]       | [`Existing`][dsp_vre.vre_results.Existing], also with another number   |
| Visibility of a private class or a private property           | [`VisibilityContext`][dsp_vre.vre_results.VisibilityContext]         | [`Existing`][dsp_vre.vre_results.Existing] for the same visibility     |
| Visibility of the files of a private class, or `LIMITED_VIEW` | [`FileVisibilityContext`][dsp_vre.vre_results.FileVisibilityContext] | [`Existing`][dsp_vre.vre_results.Existing] for the same visibility     |

!!! attention

    A visibility applies only to the data that you create after it. If a visibility failed, solve the problem before you
    create resources.

::: dsp_vre.vre_data_model.create_or_skip_data_model

### Validate before You Write

[`validate_data_model`][dsp_vre.vre_data_model.validate_data_model] finds the problems of the input
in a short time, and it changes nothing on the server. Call it before
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model], with the same input.

The script shows the [`DataModelPreview`][dsp_vre.vre_data_model.DataModelPreview] of a valid input.
An invalid input has no preview, for example if the data model `biblio` is not on the server:

```python
{% include "../examples/validate_data_model.py" %}
```

!!! attention

    A preview without problems does not mean that each write succeeds. Always read the report of
    [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] too.

::: dsp_vre.vre_data_model.validate_data_model

## Dataclasses

::: dsp_vre.vre_data_model.ClassName

::: dsp_vre.vre_data_model.PropertyName

::: dsp_vre.vre_data_model.DataModelNames

::: dsp_vre.vre_data_model.ControlledVocabularyRef

::: dsp_vre.vre_data_model.ExternalIri

::: dsp_vre.vre_data_model.DataModel

::: dsp_vre.vre_data_model.AudioClass

::: dsp_vre.vre_data_model.CompressedArchiveClass

::: dsp_vre.vre_data_model.DocumentClass

::: dsp_vre.vre_data_model.PartOf

::: dsp_vre.vre_data_model.ImageClass

::: dsp_vre.vre_data_model.PlainClass

::: dsp_vre.vre_data_model.TextClass

::: dsp_vre.vre_data_model.VideoClass

::: dsp_vre.vre_data_model.ResourceClass

::: dsp_vre.vre_data_model.BooleanProperty

::: dsp_vre.vre_data_model.ColorProperty

::: dsp_vre.vre_data_model.CommentProperty

::: dsp_vre.vre_data_model.ControlledVocabularyProperty

::: dsp_vre.vre_data_model.DateProperty

::: dsp_vre.vre_data_model.DecimalProperty

::: dsp_vre.vre_data_model.GeolocationProperty

::: dsp_vre.vre_data_model.GeonameProperty

::: dsp_vre.vre_data_model.IntegerProperty

::: dsp_vre.vre_data_model.LinkProperty

::: dsp_vre.vre_data_model.LinkToClassWithFileProperty

::: dsp_vre.vre_data_model.RegionPreviewProperty

::: dsp_vre.vre_data_model.TextFormattedProperty

::: dsp_vre.vre_data_model.TextMultiLineProperty

::: dsp_vre.vre_data_model.TextOneLineProperty

::: dsp_vre.vre_data_model.TimeProperty

::: dsp_vre.vre_data_model.UriProperty

::: dsp_vre.vre_data_model.IsPartOfProperty

::: dsp_vre.vre_data_model.SeqnumProperty

::: dsp_vre.vre_data_model.Property

::: dsp_vre.vre_data_model.CardinalityNumber

::: dsp_vre.vre_data_model.Cardinality

::: dsp_vre.vre_data_model.DataModelPreview

::: dsp_vre.vre_data_model.DataModelProblem
