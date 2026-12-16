[![PyPI version](https://badge.fury.io/py/dsp-tools.svg)](https://badge.fury.io/py/dsp-tools)

# The `ontologies` Array of a JSON Project

An ontology is a formal representation of a set of terms which represent real world objects.
Dependencies, attributes and relations of and between the individual components of the set are recorded in a logical,
formal language. In contrast to a taxonomy, which defines a mere hierarchical structure within a range of terms, an
ontology is much more a network of information of logical dependencies of term elements. Or, in other words, an ontology
defines a strict, formal "data model" for real world concepts such as "Person", "Work", "Artist" etc.

An ontology thus has to offer at least two things: 

- a set of concepts or terms (called **resource classes**) that represent concepts of real world objects
- **properties** describing these resources. These properties are linked either to a final value or may define a 
  relationship to another resource. 

Let's assume that we define a resource class called `Event` and two properties called `hasNumberOfGuests` and
`linkToCharacter`.
For a specific **instance** of an `Event`, `hasNumberOfGuests` will have a final value such as "12", whereas
`linkToCharacter` will link to an instance of a `Character`.

Within DSP, properties may be re-used for different resources. E.g. a property `hasDescription` may be used for a
resource called `Character` as well as `Event`. Therefore, the list of properties is separated from the list of
resources. The properties are assigned to the resources by defining "**cardinalities**".
A cardinality indicates if a property is mandatory or can be omitted (e.g. if unknown),
and if a property may be used several times on the same instance of a resource or not.
The cardinality definitions are explained [further below](#resource-cardinalities).



## The `ontology` Object

Example of an ontology object:

```json
{
  "name": "daschland",
  "label": "Alice in DaSCHland",
  "comment": "Data model for the two stories about Alice by Lewis Carroll, their editions, illustrations and adaptations",
  "properties": [
    ...
  ],
  "resources": [
    ...
  ]
}
```



### Ontology: `name`

(required)

`"name": "<string>"`

The ontology's (short) name should be in the form of a [xsd:NCNAME](https://www.w3.org/TR/xmlschema11-2/#NCName). This
means a string without blanks or special characters but `-` and `_` are allowed (although not as first character).



### Ontology: `label`

(required)

`"label": "<string>"`

A string that provides the full name of the ontology.



### Ontology: `comment`

(required)

`"comment": "<string>"`

A string that describes the data model.

The `get` command does not write a comment if the ontology on the server has none.
Add a comment to such a file before you use it with `create`.



### Ontology: `properties`

(required)

`"properties": [<property-definition>, <property-definition>, ...]`

A `properties` array contains all properties used to describe resources in the ontology. A property has to be of a
certain data type. It is not possible to create a custom data type.

The following fields are mandatory:

- `name`
- `labels`
- `comments`
- `super`
- `object`
- `gui_element`

The following fields are optional:

- `subject`
- `gui_attributes`

A detailed description of `properties` can be found [below](#the-property-object).



### Ontology: `resources`

(required)

The resource classes are the primary entities of the data model. They are the actual objects inside a terminology space.
A resource class can be seen as a template for the representation of a real object that is represented in the DSP. A
resource class defines properties (*data fields*). For each of these properties a data type as well as the cardinality
has to be provided.

`"resources": [<resource-definition>, <resource-definition>, ...]`

A resource object needs to have the following fields:

- `name`
- `labels`
- `comments`
- `super`
- `cardinalities`*

A detailed description of `resources` can be found [below](#the-resource-object).

(*It is technically possible to have a resource without cardinalities,
but in most cases it doesn't make sense to omit them.)



## The `property` Object

```json
{
  "name": "hasQuote",
  "subject": ":Character",
  "object": "TextValue",
  "super": [
      "hasValue"
  ],
  "labels": {
    "en": "Quote",
    "fr": "Citation"
  },
  "comments": {
    "en": "Words that the character speaks, copied exactly from the original text",
    "fr": "Paroles du personnage, copiées exactement du texte original"
  },
  "gui_element": "Richtext"
}
```



### Property: `name`

(required)

`"name": "<string>"`

A name for the property, e.g. `hasChapterNumber`, `linkToLocation`, `isPartOfCharacter`. It should be in the form of
a [xsd:NCNAME](https://www.w3.org/TR/xmlschema11-2/#NCName). This means a string without blanks or special characters
but `-` and `_` are allowed (although not as first character).

By convention, property names start with a lower case letter.



### Property: `label`

(required)

`"labels": {"<language>": "<string>", ...}`

Collection of `labels` for the property as strings with language tag 
(currently, `en`, `de`, `fr`, `it`, and `rm` are supported).
The `labels` must contain `en`.
Each label and each comment must contain at least one character that is not whitespace.
`labels` and `comments` must have the same languages.
For example, if there is a `de` label, there must also be a `de` comment, and the reverse.



### Property: `comments`

(required)

`"comments": { "<lang>": "<comment>", "<lang>": "<comment>", ... }`

Comments with language tags. Currently, `de`, `en`, `fr`, `it`, and `rm` are supported. 
The `comments` must contain `en`, and they must have the same languages as the [`labels`](#property-label).
See [how to write a good comment](#how-to-write-a-good-comment).



### Property: `super`

(required)

`"super": ["<super-property>", "<super-property>, ...]`

A property is always derived from at least one other property. There are three groups of properties that can serve as 
super-property:

- DSP base properties
- properties defined in external ontologies
- properties defined in the project ontology itself

The syntax how to refer to these different groups of properties is described 
[here](./caveats.md#referencing-ontologies).

The following DSP base properties are available:

- `hasValue`: This is the most general case, 
  to be used in all cases when your property is none of the special cases below.
- `hasLinkTo`: a link to another resource
- `hasRegionPreview`: a link to a Region resource whose value is rendered as a region preview.
- `isPartOf`: A special variant of `hasLinkTo`. It says that an instance of the given resource class is an integral part
  of another resource class. E.g. a "page" is part of a "book".
- `seqnum`: An integer that is used to define a sequence number in an ordered set of instances, 
  e.g. the ordering of the pages in a book. 
  A resource that has a property derived from `seqnum` must also have a property derived from `isPartOf`.
- `hasColor`: Defines a color value.  
- `hasComment`: Defines a standard comment.



### Property: `subject`

(optional)

`"subject": "<resource-class>"`

The `subject` defines the resource class the property can be used on. It has to be provided as prefixed name of the 
resource class (see [here](./caveats.md#referencing-ontologies) on how prefixed names are used).



### Property: `object`, `gui_element`, `gui_attributes`

These three are related as follows:

- `object` (required) is used to define the data type of the value that the property will store. 
- `gui_element` (required) depends on the value of `object`.
- `gui_attributes` only required by the `gui_element` `List`.

#### Overview

| DSP base property (`super`)           | `object`                                                           | `gui_element`                          |
| ------------------------------------- | ------------------------------------------------------------------ | -------------------------------------- |
| hasValue                              | BooleanValue                                                       | Checkbox                               |
| hasColor                              | ColorValue                                                         | Colorpicker                            |
| hasValue                              | DateValue                                                          | Date                                   |
| hasValue                              | DecimalValue                                                       | Spinbox, <br>SimpleText                |
| hasValue                              | GeolocationValue                                                   | Geolocation                            |
| hasValue                              | GeonameValue                                                       | Geonames                               |
| hasValue                              | IntValue                                                           | Spinbox, <br>SimpleText                |
| hasValue                              | ListValue                                                          | List                                   |
| hasValue                              | TextValue                                                          | SimpleText, <br>Textarea, <br>Richtext |
| hasComment                            | TextValue                                                          | Richtext                               |
| hasValue                              | TimeValue                                                          | TimeStamp                              |
| hasValue                              | UriValue                                                           | SimpleText                             |
| hasLinkTo                             | (resourceclass)                                                    | Searchbox                              |
| hasRegionPreview                      | RegionPreviewValue                                                 | RegionPreview                          |
| hasRepresentation                     | Representation                                                     | Searchbox                              |
| isPartOf                              | (resourceclass)                                                    | Searchbox                              |
| seqnum                                | IntValue                                                           | Spinbox, <br>SimpleText                |


#### `BooleanValue`

`"object": "BooleanValue"`

Represents a Boolean ("true" or "false"). 
See the [xmlupload documentation](../../data-file/xml-data-file.md#boolean-prop) for more information.

*gui_elements*:

- `Checkbox`: The only GUI element for boolean values: a box to check or uncheck

Example:

```json
{
  "name": "isDangerous",
  "super": [
    "hasValue"
  ],
  "object": "BooleanValue",
  "labels": {
    "en": "Dangerous"
  },
  "comments": {
    "en": "Checked if the event puts a character in danger, for example the fall down the rabbit hole"
  },
  "gui_element": "Checkbox"
}
```


#### `ColorValue`

`"object": "ColorValue"`

A string representation of a color in the hexadecimal form. 
See the [xmlupload documentation](../../data-file/xml-data-file.md#color-prop) for more information.

*gui_elements*:

- `Colorpicker`: The only GUI element for colors. It's used to choose a color.

Example:

```json
{
  "name": "hasColor",
  "super": [
    "hasColor"
  ],
  "object": "ColorValue",
  "labels": {
    "en": "Colour"
  },
  "comments": {
    "en": "Main colour of the book cover, used to compare the designs of the editions"
  },
  "gui_element": "Colorpicker"
}
```


#### `DateValue`

`object": "DateValue"`  

Represents a date. It's a string with the format `calendar:start:end`. 
See the [xmlupload documentation](../../data-file/xml-data-file.md#date-prop) for more information.

*gui_elements*:

- `Date`: The only GUI element for *DateValue*. A date picker GUI.

Example:

```json
{
  "name": "hasDate",
  "super": [
    "hasValue"
  ],
  "object": "DateValue",
  "labels": {
    "en": "Publication Date"
  },
  "comments": {
    "en": "Date when the edition was published, not the date when the story was written"
  },
  "gui_element": "Date"
}
```


#### `DecimalValue`

`"object": "DecimalValue"`

A number with decimal point. 
See the [xmlupload documentation](../../data-file/xml-data-file.md#decimal-prop) for more information.

*gui_elements*:

- `Spinbox`: Provides a Spinbox to select a decimal value.
- `SimpleText`: A simple text entry box (one line only).

Example:

```json
{
  "name": "hasFileSize",
  "super": [
    "hasValue"
  ],
  "object": "DecimalValue",
  "labels": {
    "en": "File Size (Mb)"
  },
  "comments": {
    "en": "Size of the original file in megabytes, before the upload to DSP"
  },
  "gui_element": "SimpleText"
}
```


#### `GeolocationValue`

`"object": "GeolocationValue"`

Represents a geographic location, i.e. a point on Earth, as coordinates in a known coordinate reference system.
See the [xmlupload documentation](../../data-file/xml-data-file.md#geolocation-prop) for more information.

This is distinct from *GeonameValue*, which references a named place in the geonames.org authority file,
and from *GeomValue*, which describes a region on an image.

*gui_elements*:

- `Geolocation`: The only GUI element for *GeolocationValue*. Fields for the two coordinates,
  an optional elevation, and a dropdown to select the coordinate reference system.

Example:

```json
{
  "name": "hasGeolocation",
  "super": [
    "hasValue"
  ],
  "object": "GeolocationValue",
  "labels": {
    "en": "Geolocation"
  },
  "comments": {
    "en": "Exact point of a real-world location, for example a building in Oxford"
  },
  "gui_element": "Geolocation"
}
```


#### `GeonameValue`

`"object": "GeonameValue"`

Represents a location ID of [geonames.org](https://www.geonames.org). 
See the [xmlupload documentation](../../data-file/xml-data-file.md#geoname-prop) for more information.

*gui_elements*:

- `Geonames`: The only GUI element for *GeonameValue*. A dropdown to select a geonames.org location, either by ID if 
  digits are typed in, or by name if letters are typed in.

Example:

```json
{
  "name": "hasGeoname",
  "super": [
    "hasValue"
  ],
  "object": "GeonameValue",
  "labels": {
    "en": "Geoname"
  },
  "comments": {
    "en": "Town or region in the real world where a scene of the story takes place"
  },
  "gui_element": "Geonames"
}
```


#### `IntValue`

`"object": "IntValue"`

Represents an integer value. 
See the [xmlupload documentation](../../data-file/xml-data-file.md#integer-prop) for more information.

*gui_elements*:

- `Spinbox`: A GUI element for *IntValue*. 
  A text field with and an "up" and a "down" button for increment/decrement.
- `SimpleText`: A simple text entry box (one line only).

Example:

```json
{
  "name": "hasNumberOfGuests",
  "super": [
    "hasValue"
  ],
  "object": "IntValue",
  "labels": {
    "en": "Number of Guests"
  },
  "comments": {
    "en": "Number of characters who attend a social event, for example the mad tea party"
  },
  "gui_element": "SimpleText"
}
```


#### `ListValue`

`"object": "ListValue"`

Represents a node of a (possibly hierarchical) list. 
See the [xmlupload documentation](../../data-file/xml-data-file.md#list-prop) for more information.

*gui_elements / gui_attributes*:

- `List`: A GUI element for *ListValue*. A dropdown to select a list node.
    - *gui_attributes (required)*:
        - `hlist: list-name`: 
          The name of a list defined in the [`lists` section](./overview.md#lists).


Example:

```json
{
  "name": "hasRoleList",
  "super": [
    "hasValue"
  ],
  "object": "ListValue",
  "labels": {
    "en": "Role"
  },
  "comments": {
    "en": "Tells if the character is a main character or a secondary character"
  },
  "gui_element": "List",
  "gui_attributes": {
    "hlist": "Role"
  }
}
```


### `RegionPreviewValue`

`"object": "RegionPreviewValue"`

A value pointing to a `Region` resource (displayed as an *Annotation* in DSP-APP) so that the region's 
image area is rendered as a standalone preview (a cropped image) on the resource. 
Has to be used in combination with `"super": ["hasRegionPreview"]`.
[xmlupload documentation](../../data-file/xml-data-file.md#region-preview-prop) for more information.

*gui_elements*:

- `RegionPreview`: The only GUI element for *hasRegionPreview*.

Example:

```json
{
  "name": "hasPreview",
  "super": [
    "hasRegionPreview"
  ],
  "object": "RegionPreviewValue",
  "labels": {
    "en": "Image preview"
  },
  "comments": {
    "en": "Region of an illustration that shows the character, displayed as a cropped image"
  },
  "gui_element": "RegionPreview"
}
```


#### `TextValue`

`"object": "TextValue"`

There are three different `TextValue` types that can be specified in the ontology,
namely `SimpleText`, `Textarea` and `Richtext`.
The type is indicated through the `gui_element`. 

A short overview how to choose the most suitable `TextValue` type for a particular property:

- `SimpleText`
    - Suitable for a one-line text entry.
    - Specifics:
        - Must not contain line breaks.
        - Must not contain formatting or mark-up of any kind (XML, HTML, markdown, etc.).
- `Textarea`
    - Suitable for a longer text without mark-up.
    - Specifics:
        - Line breaks are allowed.
        - Line breaks can be indicated through an escape sequence or by putting the text on a new line in the XML.
        - Must not contain formatting or mark-up of any kind (XML, HTML, markdown, etc.).
- `Richtext`
    - Suitable for a longer text containing the 
      [DSP standard mark-up](https://docs.dasch.swiss/DSP-API/03-endpoints/api-v2/text/standard-standoff/).
    - Please note that `Richtext` values use much more space in the database than the other types. 
      To economize space in the database, we advise to use it only if mark-up is required.
    - Specifics:
        - Line breaks indicated through an escape sequence will not be displayed.
        - To create a line break, the tag `<br/>` should be used or the text should be wrapped in a paragraph `<p>`.
        - If your original text contains mark-up other than the DSP standard, it must either be removed or converted.


*gui_elements*:

- `SimpleText`: one-line text entry box (for text **without** markup)
- `Textarea`: multiline text entry box (for text **without** markup)
- `Richtext`: multiline rich-text editor (for text **with** markup)

Example:

```json
{
  "name": "hasCast",
  "super": [
    "hasValue"
  ],
  "object": "TextValue",
  "labels": {
    "en": "Cast"
  },
  "comments": {
    "en": "Actors of the film adaptation and the characters they play, one actor per line"
  },
  "gui_element": "Textarea"
}
```


#### `hasComment` Property

`"object": "TextValue"`

This property is a text field with formatted text. 

Example:

```json
{
  "name": "hasEditorialNote",
  "super": [
    "hasComment"
  ],
  "object": "TextValue",
  "labels": {
    "de": "Redaktionelle Anmerkung",
    "en": "Editorial note",
    "fr": "Note éditoriale"
  },
  "comments": {
    "de": "Anmerkung der Redaktion, wie die Figur in den Ausgaben und Verfilmungen dargestellt wird",
    "en": "Note by the editors on how the character is portrayed in the editions and film adaptations",
    "fr": "Note des éditeurs sur la représentation du personnage dans les éditions et les adaptations"
  },
  "gui_element": "Richtext"
}
```


#### `TimeValue`

`"object": "TimeValue"`

A time value represents a precise moment in time in the Gregorian calendar. See the 
[xmlupload documentation](../../data-file/xml-data-file.md#time-prop) for more information.

*gui_elements*:

- `TimeStamp`: A GUI element for *TimeValue* which contains a date picker and a time picker.

Example:

```json
{
  "name": "hasTimeStamp",
  "super": [
    "hasValue"
  ],
  "object": "TimeValue",
  "labels": {
    "en": "Time Stamp (file)"
  },
  "comments": {
    "en": "Date and time of the last change to the original file, as given by the file system"
  },
  "gui_element": "TimeStamp"
}
```


#### `UriValue`

`"object": "UriValue"`

Represents an URI. See the [xmlupload documentation](../../data-file/xml-data-file.md#uri-prop) for more information.

*gui_elements*:

- `SimpleText`: A simple text entry box (one line only).

Example:

```json
{
  "name": "hasWikidataLink",
  "super": [
    "hasValue"
  ],
  "object": "UriValue",
  "labels": {
    "en": "Wikidata ID"
  },
  "comments": {
    "en": "Wikidata entry of the same character, with more data and identifiers in other databases"
  },
  "gui_element": "SimpleText"
}
```


### Link-Properties

Link-properties do not follow the pattern of the previous data types, because they do not connect to a final value but 
to an existing resource. Thus, the `object` denominates the resource class the link will point to.


#### `hasLinkTo` Property

`"object": "<resourceclass>"`

The most basic kind of link-property is the `hasLinkTo` property. Its "super" element has to be `hasLinkTo` or derived 
from `hasLinkTo`. There are different groups of resource classes that can be the object:

- project resources: a resource class defined in the present ontology itself
- external resources: a resource class defined in another ontology
- DSP base resources:
    - `Resource`: the most generic one, can point to any resource class, be it a DSP base resource, a project resource, 
      or an external resource. `Resource` is at the very top of the inheritance hierarchy.
    - `Region`: a region in an image (displayed as an *Annotation* in DSP-APP)
    - `StillImageRepresentation`, `MovingImageRepresentation`, `TextRepresentation`, `AudioRepresentation`, 
      `DDDRepresentation`, `DocumentRepresentation`, or `ArchiveRepresentation`

The syntax how to refer to these different groups of resources is described [here](./caveats.md#referencing-ontologies).

*gui_elements*:

- `Searchbox`: The only GUI element for *hasLinkTo*. Allows searching resources by entering the target resource name.

Example:

```json
{
  "name": "linkToCharacterProtagonist",
  "super": [
    "hasLinkTo"
  ],
  "object": ":Character",
  "labels": {
    "en": "Protagonist(s)"
  },
  "comments": {
    "en": "Character on whose side the reader stands in the conflict, for example Alice at the trial"
  },
  "gui_element": "Searchbox"
}
```

#### `hasRepresentation` Property

`"object": "Representation"`

A property pointing to the DSP base resource class `Representation`, which is the parent class of the DSP base resource 
classes `StillImageRepresentation`, `AudioRepresentation`, `MovingImageRepresentation`, ... Has to be used in 
combination with `"super": ["hasRepresentation"]`. 
This generic property can point to any type of the aforementioned representations, or to a subclass of them. See the 
[xmlupload documentation](../../data-file/xml-data-file.md#resptr-prop) for more information.

*gui_elements*:

- `Searchbox`: Allows searching resources that have super class `Representation` 
  by entering at least 3 characters into a searchbox.

Example:

```json
{
  "name": "hasIllustration",
  "super": [
    "hasRepresentation"
  ],
  "object": "Representation",
  "labels": {
    "en": "Illustration"
  },
  "comments": {
    "en": "Image, audio recording or film scene that illustrates the chapter"
  },
  "gui_element": "Searchbox"
}
```


#### `isPartOf` Property

`"object": "<resourceclass>"`

A special case of linked resources are resources in a part-whole relation, 
i.e. resources that are composed of other resources. 
A `isPartOf` property has to be added to the resource that is part of another resource. 
In case of resources that are of type `StillImageRepresentation`, 
an additional property derived from `seqnum` with object `IntValue` is required. 
When defined, the user is able to leaf through the parts of a compound object, 
e.g. to leaf through pages of a book.

The DSP base properties `isPartOf` and `seqnum` 
can be used to derive a custom property from them, 
or they can be used directly as cardinalities in a resource. 
The example below shows both possibilities.

*gui_elements*:

- `Searchbox`: The only GUI element for *isPartOf*. Allows searching resources by entering the target resource name.

Example:

```json
"properties": [
    {
        "name": "isPartOfCharacter",
        "super": ["isPartOf"],
        "object": ":Character",
        "labels": {"en": "Character(s) on the image"},
        "comments": {"en": "Character on the image. All images of a character form one compound object."},
        "gui_element": "Searchbox"
    },
    {
        "name": "hasSeqnum",
        "super": ["seqnum"],
        "object": "IntValue",
        "labels": {"en": "Position"},
        "comments": {"en": "Position of the image among all images of the character"},
        "gui_element": "SimpleText"
    }
],
"resources": [
    {
        "name": "Image",
        "labels": {"en": "06. Image"},
        "comments": {"en": "Images that illustrate the original and alternative stories."},
        "super": "StillImageRepresentation",
        "cardinalities": [
            {
                "propname": ":isPartOfCharacter",
                "cardinality": "0-n"
            },
            {
                "propname": ":hasSeqnum",
                "cardinality": "0-1"
            }
        ]
    },
    {
        "name": "ManuscriptPage",
        "labels": {"en": "Manuscript Page"},
        "comments": {"en": "Scan of one page of the handwritten manuscript of a story, in the order of the manuscript"},
        "super": "StillImageRepresentation",
        "cardinalities": [
            {
                "propname": "isPartOf",
                "cardinality": "1"
            },
            {
                "propname": "seqnum",
                "cardinality": "1"
            }
        ]
    }
]
```


#### `seqnum` Property

`"object": "IntValue"`

This property can be attached to a `StillImageRepresentation`, together with `isPartOf`. The `seqnum` is then the page
number of the image inside the compound object. Apart from this, `seqnum` is like an integer property. See the 
[xmlupload documentation](../../data-file/xml-data-file.md#integer-prop) for more information.

*gui_elements*:

- `Spinbox`: A GUI element for *IntValue*. 
  A text field with and an "up" and a "down" button for increment/decrement.
- `SimpleText`: A simple text entry box (one line only). 

Example: See the [`isPartOf` Property](#ispartof-property) above.




## The `resource` Object

```json
{
  "name": "BookEdition",
  "labels": {
    "de": "07. Ausgabe",
    "en": "07. Edition",
    "fr": "07. Edition",
    "it": "07. Edizione"
  },
  "super": "DocumentRepresentation",
  "comments": {
    "de": "Ausgaben der Geschichten. Jede Ausgabe ist mit der darin enthaltenen Geschichte verknüpft.",
    "en": "Editions of the stories. Each edition is linked to the story they contain.",
    "fr": "Éditions des récits. Chaque édition est liée au récit qu'elle contient.",
    "it": "Edizioni delle storie. Ogni edizione è collegata alla storia che contiene."
  },
  "cardinalities": [
    {
      "propname": ":hasDescription",
      "gui_order": 1,
      "cardinality": "0-n"
    },
    {
      "propname": ":hasDate",
      "gui_order": 2,
      "cardinality": "0-1"
    },
    {
      "propname": ":hasWikidataLink",
      "gui_order": 3,
      "cardinality": "0-1"
    }
  ]
}
```



### Resource: `name`

(required)

`"name": "<string>"`

A name for the resource, e.g. "Story", "Character", "Location". It should be in the form of
a [xsd:NCNAME](https://www.w3.org/TR/xmlschema11-2/#NCName). This means a string without blanks or special characters
but `-` and `_` are allowed (although not as first character).

By convention, resource names start with an upper case letter.



### Resource: `labels`

(required)

`"labels": {"<language>": "<string>", ...}`

Collection of `labels` for the resource as strings with language tag 
(currently, `en`, `de`, `fr`, `it`, and `rm` are supported).
The `labels` must contain `en`.
Each label and each comment must contain at least one character that is not whitespace.
`labels` and `comments` must have the same languages.
For example, if there is a `de` label, there must also be a `de` comment, and the reverse.


### Resource: `super`

(required)

`"super": ["<super-resource>", "<super-resource>", ...]`

A resource is always derived from at least one other resource. There are three groups of resources that can serve 
as super-resource:

- DSP base resources
- resources defined in external ontologies
- resources defined in the project ontology itself

The syntax how to refer to these different groups of resources is described [here](caveats.md#referencing-ontologies).

The following base resources can be used as super-resource:

- `Resource`: A generic resource representing an item from the real world. 
  This is the most general case, 
  to be used in all cases when your resource is none of the special cases below.
- `ArchiveRepresentation`: A resource representing an archive file (e.g. ZIP)
- `AudioRepresentation`: A resource representing an audio file
- `DDDRepresentation`: A resource representing a 3-D representation (not yet implemented)
- `DocumentRepresentation`: A resource representing an opaque document (e.g. a PDF)
- `MovingImageRepresentation`: A resource representing a video
- `StillImageRepresentation`: A resource representing an image
- `TextRepresentation`: A resource representing a text

**File Extensions**: An overview of the supported file types per representation can be found in the 
[xmlupload documentation](../../data-file/xml-data-file.md#bitstream).



### Resource: `cardinalities`

(required*)

```json
"cardinalities": [
  {
    "propname": ":hasQuote",
    "gui_order": 1,
    "cardinality": "1-n"
  },
  {
    ...
  }
]
```

An array that contains information about the relation between resources and properties. 
It tells what properties a resource can have 
as well as how many values a property can have.
A cardinality is defined as follows:

- `propname` (mandatory): The name of the property. 
  If it's used in the form `:my_property`, the current ontology is referenced.
  If the property was defined in another ontology, the prefix of that ontology must be provided.
- `gui_order` (optional): By default, DSP-APP displays the properties in the order 
  how they are defined in the `cardinalities` array.
  If you prefer another order, you can provide a positive integer here.
  Example: You order the propnames alphabetically in the JSON file, 
  but they should be displayed in another order in DSP-APP.
- `cardinality` (mandatory): Indicates how often a given property may occur. The possible values are:
    - `"1"`: exactly once (mandatory one value and only one)
    - `"0-1"`: The value may be omitted, but can occur only once.
    - `"1-n"`: At least one value must be present, but multiple values may be present.
    - `"0-n"`: The value may be omitted, but may also occur multiple times.

(*A resource can have no cardinalities.
If the `super` is a class of the own ontology, the child class will inherit the cardinalities. 
If this is not the case then no properties can be used with this class.)



### Resource: `comments`

(required)

`"comments": { "<lang>": "<comment>", "<lang>": "<comment>", ... }`

Comments with language tags
(currently, `en`, `de`, `fr`, `it`, and `rm` are supported).
The `comments` must contain `en`, and they must have the same languages as the [`labels`](#resource-labels).
See [how to write a good comment](#how-to-write-a-good-comment).



## How to Write a Good Comment

A comment explains what a resource class or a property means in your project.
Other users read it to understand your data model.

- Tell what the values describe, where they come from, and how to interpret them.
- Tell how a resource class relates to other resource classes.
- Do not repeat the label, the value type, or the GUI element.

Example for the property `hasChapterNumber`, with the label "Chapter Number":

- Bad: "Number of the chapter". The label already says this.
- Good: "Position of the chapter in its story, as numbered in the first edition".
