# Data Model

A data model holds classes and properties.
A class has cardinalities: each cardinality says how many values of a property a resource of the class has.
See the [example](workflows/set-up-project.md#example).

## Names and References

A class or a property has a name and the name of its data model.
`ClassName` and `PropertyName` hold both. Other items use these names to refer to a class or a property.
`names` binds the name of a data model, for short names.
The factories of a data model, a class and a property take the bound name as the first parameter:

```python
from dsp_vre.data_model import classes
from dsp_vre.data_model import data_models
from dsp_vre.data_model import properties
from dsp_vre.names import names
from dsp_vre.texts import label

biblio = names("biblio")
biblio.cls("Book")  # ClassName(data_model="biblio", name="Book")
biblio.prop("title")  # PropertyName(data_model="biblio", name="title")

data_models.data_model(biblio, label="Bibliography")
properties.text_one_line(biblio.prop("title"), label=label(en="Title"))
classes.plain(biblio.cls("Book"), label=label(en="Book"))
```

A class or a property can refer to an item of another data model of the project.
The other data model can be in the input or on the server.

The references to other items are:

- `ControlledVocabularyRef`: a controlled vocabulary of the project, for `properties.controlled_vocabulary`.
- `ExternalIri`: a class or a property of an external ontology, for `external_mappings`.

::: dsp_vre.names
    options:
        heading_level: 3

::: dsp_vre.refs
    options:
        heading_level: 3

::: dsp_vre.models.names
    options:
        heading_level: 3

::: dsp_vre.models.refs
    options:
        heading_level: 3


## Data Models

`data_models.data_model` builds a data model.

::: dsp_vre.data_model.data_models.data_model
    options:
        heading_level: 3
        show_root_heading: true

::: dsp_vre.data_model.models.data_model
    options:
        heading_level: 3

## Classes

Each factory in `classes` gives the class a different super-class of `knora-api`.
The super-class sets the type of file that a resource of the class has:

| Factory              | Super-class                 | File               |
| -------------------- | --------------------------- | ------------------ |
| `plain`              | `Resource`                  | none               |
| `image`              | `StillImageRepresentation`  | image              |
| `video`              | `MovingImageRepresentation` | video              |
| `audio`              | `AudioRepresentation`       | audio              |
| `document`           | `DocumentRepresentation`    | document           |
| `text`               | `TextRepresentation`        | text               |
| `compressed_archive` | `ArchiveRepresentation`     | compressed archive |

`project_super_classes` replaces the super-class of `knora-api` with classes of the project.

An image class can be part of a compound object.
Give it `part_of=classes.part_of(target=...)`.
The target is a plain class. `add_data_model` adds the cardinalities of `isPartOf` and `seqnum` to the image class.
Give `is_part_of` and `seqnum` to use custom properties instead of the properties of `knora-api`.

::: dsp_vre.data_model.classes
    options:
        heading_level: 3

::: dsp_vre.data_model.models.classes
    options:
        heading_level: 3


## Properties

Each factory in `properties` sets the type of value of the property.
`link` and `link_to_class_with_file` take an optional `target_restriction`: the class of the linked resource.
`controlled_vocabulary` takes the controlled vocabulary of its values.

::: dsp_vre.data_model.properties
    options:
        heading_level: 3

::: dsp_vre.data_model.models.properties
    options:
        heading_level: 3


## Cardinalities

Each factory in `cardinalities` sets the number of values: `zero_or_one`, `one`, `zero_or_more`, `one_or_more`.
The order in the list of the class is the order in the user interface.

::: dsp_vre.data_model.cardinalities
    options:
        heading_level: 3

::: dsp_vre.data_model.models.cardinality
    options:
        heading_level: 3

## Operations

`add_data_model` writes data models, classes and properties to a project.
See [Set up a project](workflows/set-up-project.md).

::: dsp_vre.data_model.data_models.add_data_model
    options:
        heading_level: 3
        show_root_heading: true
