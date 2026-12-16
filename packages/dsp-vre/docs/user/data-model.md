# Data Model

A data model holds classes and properties.
A class has cardinalities: each cardinality says how many values of a property a resource of the class has.
See the [example](workflows/set-up-project.md#example).

## Build the Input

### Names and References

A class or a property has a name and the name of its data model.
`ClassName` and `PropertyName` hold both. Other items use these names to refer to a class or a property.
`names` binds the name of a data model, for short names.
The factories of a data model, a class and a property take the bound name as the first parameter:

```python
from dsp_vre import vre_data_model
from dsp_vre import vre_texts

biblio = vre_data_model.names("biblio")
biblio.cls("Book")  # ClassName(data_model="biblio", name="Book")
biblio.prop("title")  # PropertyName(data_model="biblio", name="title")

vre_data_model.data_model(biblio, label="Bibliography")
vre_data_model.text_one_line_property(biblio.prop("title"), label=vre_texts.label(en="Title"))
vre_data_model.plain_class(biblio.cls("Book"), label=vre_texts.label(en="Book"))
```

A class or a property can refer to an item of another data model of the project.
The other data model can be in the input or on the server.

The references to other items are:

- `ControlledVocabularyRef`: a controlled vocabulary of the project, for `controlled_vocabulary_property`.
- `ExternalIri`: a class or a property of an external ontology, for `external_mappings`.

::: dsp_vre._names
    options:
        heading_level: 4

::: dsp_vre._refs
    options:
        heading_level: 4

### Data Models

`data_model` builds a data model.

::: dsp_vre._data_model.data_models
    options:
        heading_level: 4

### Classes

Each class factory gives the class a different super-class of `knora-api`.
The super-class sets the type of file that a resource of the class has:

| Factory                    | Super-class                 | File               |
| -------------------------- | --------------------------- | ------------------ |
| `plain_class`              | `Resource`                  | none               |
| `image_class`              | `StillImageRepresentation`  | image              |
| `video_class`              | `MovingImageRepresentation` | video              |
| `audio_class`              | `AudioRepresentation`       | audio              |
| `document_class`           | `DocumentRepresentation`    | document           |
| `text_class`               | `TextRepresentation`        | text               |
| `compressed_archive_class` | `ArchiveRepresentation`     | compressed archive |

`project_super_classes` replaces the super-class of `knora-api` with classes of the project.

::: dsp_vre._data_model.classes
    options:
        heading_level: 4

### Properties

Each property factory sets the type of value of the property.
`link_property` and `link_to_class_with_file_property` take an optional `target_restriction`: the class of the linked resource.
`controlled_vocabulary_property` takes the controlled vocabulary of its values.

::: dsp_vre._data_model.properties
    options:
        heading_level: 4

### Compound Objects

An image class can be part of a compound object, for example a page of a book.
`part_of(target=...)` builds the setting. Give it to the image class as `part_of`.
The target is a plain class. `add_data_model` adds the cardinalities of `isPartOf` and `seqnum` to the image class.
`is_part_of_property` and `seqnum_property` build custom properties.
Use them only in `part_of`, when you want your own names for the link and for the order of the images.
They are not standalone properties: `add_data_model` does not take them in `properties`.

::: dsp_vre._data_model.compound_objects
    options:
        heading_level: 4

### Cardinalities

Each cardinality factory sets the number of values: `zero_or_one_cardinality`, `one_cardinality`,
`zero_or_more_cardinality`, `one_or_more_cardinality`.
The order in the list of the class is the order in the user interface.

::: dsp_vre._data_model.cardinalities
    options:
        heading_level: 4

## Server Operations

`add_data_model` writes data models, classes and properties to a project.
A class or a property can go into a new data model or into one on the server.

- An item whose name is in the project exists. The result lists it in `skipped`.
- A class that exists gets no cardinalities.
- `dry_run=True` validates the input against the server and writes nothing.

::: dsp_vre._data_model.operations

## Dataclasses

::: dsp_vre._models.names

::: dsp_vre._models.refs

::: dsp_vre._data_model.models.data_model

::: dsp_vre._data_model.models.classes

::: dsp_vre._data_model.models.properties

::: dsp_vre._data_model.models.cardinality
