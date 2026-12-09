[![PyPI version](https://badge.fury.io/py/dsp-tools.svg)](https://badge.fury.io/py/dsp-tools)

# The XML File Format for Importing Data

With the [`xmlupload`](./data-file-commands.md#xmlupload) command, 
data can be imported into a DSP repository (on a DSP server) from an XML file. 
The import file is a standard XML file as described on this page.
After a successful upload of the data, 
an output file is written (called `id2iri_mapping_[timestamp].json`)
with the mapping from the internal IDs used inside the XML 
to their corresponding IRIs which uniquely identify them inside DSP. 
This file should be kept if a second data delivery is added at a later point of time 
[see here](../special-workflows/workflow-xmlupload.md).

The import file must start with the standard XML header:

```xml
<?xml version='1.0' encoding='utf-8'?>
```


## The Root Element `<knora>`

The `<knora>` element describes all resources that should be imported. It has the following attributes:

- `xmlns`: XML namespace identifier (required, always the same)
- `xmlns:xsi`: URL to the XML Schema instance namespace of W3C (required, always the same)
- `xsi:schemaLocation`: URL to the DSP XML schema, located in the DSP-TOOLS GitHub repository (required, always the same)
- `shortcode`: project shortcode, e.g. "0801" (required, dependent on the project)
- `default-ontology`: name of the ontology (required, dependent on the project)
- `use-project-default-resource-authorship` (optional): if `true`, every resource without its own
  [`authorship-id`](#resource-authorship-authorship-id-on-the-resource) is given the project's
  [`default_data_authorship`](../data-model/json-project/overview.md#default_data_authorship) during
  `xmlupload`. The upload aborts if the project has no default authorship defined. This attribute is
  usually not written by hand, but produced by the xmllib
  [`apply_default_resource_authorship=xmllib.ResourceAuthorshipDefault.PROJECT_DEFAULT`](../xmllib-docs/overview.md#setting-the-authorship-of-a-resource)
  option.

The `<knora>` element may look as follows:

```xml
<knora
    xmlns="https://dasch.swiss/schema"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="https://dasch.swiss/schema https://raw.githubusercontent.com/dasch-swiss/dsp-tools/main/packages/dsp-tools/src/dsp_tools/resources/schema/data.xsd"
    shortcode="0806"
    default-ontology="webern">
 ...
</knora>
```


## DSP Permissions

The DSP server provides access control for every resource and every property.

!!! tip

    Looking for a user-friendly introduction to the permissions system? 
    Head over to the [Permissions Guide](../permissions-guide.md).


### Groups

The user doesn't hold the permissions directly, but belongs to an arbitrary number of groups which hold the
permissions. There are **built-in groups** and **project specific groups**:

- **Built-in groups**: Every user is automatically in at least one of the following built-in groups:
    - `UnknownUser`: The user is not known to DSP (not logged in).
    - `KnownUser`: The user is logged in, but not a member of the project the data element belongs to.
    - `ProjectMember`: The user belongs to the same project as the data element.
    - `ProjectAdmin`: The user is project administrator in the project the data element belongs to.
    - `Creator`: The user is the owner of the element (created the element).
    - `SystemAdmin`: The user is a system administrator.
- **Project specific groups**: 
    - can be defined in the [JSON project file](../data-model/json-project/overview.md#groups)


### Rights

A group can have exactly one of these rights:

- (no right): If no permission is defined for a certain group of users, these users cannot view any resources/values.
- `RV` _restricted view permission_: Same as `V`, 
  but if it is applied to an image, the image is shown with a reduced resolution or with a watermark overlay.
- `V` _view permission_: The user can view a resource or a value, but cannot modify it.
- `M` _modify permission_: The user can modify the element, but cannot mark it as deleted. 
  The original resource or value will be preserved.
- `D` _delete permission_: The user is allowed to mark an element as deleted. 
  The original resource or value will be preserved.
- `CR` _change right permission_: The user can change the permission of a resource or value. 
  The user is also allowed to permanently delete (erase) a resource.

Every right of this row includes all previous rights.


### Defining Permissions With the `<permissions>` Element

!!! tip

    Looking for a user-friendly introduction to the permissions system? 
    Head over to the [Permissions Guide](../permissions-guide.md).

The `<permissions>` element defines a _permission ID_ that can subsequently be used in a 
[permissions attribute](#using-permissions-with-the-permissions-attribute) of a `<resource>` or `<xyz-prop>` tag.

It is optional to define permission IDs in the XML. 
If not defined, the project's default permissions are applied, 
as defined in the [JSON project file](../data-model/json-project/overview.md#default_permissions). 

If the resources/values in your XML should have permissions 
that are different from the project's defaults,
you have to use the `<permissions>` elements to define permission IDs.

The `<permissions>` element defines which rights are given to which groups.
The canonical standard that we recommend are these 3 permission IDs:

```xml
<permissions id="public">
    <allow group="UnknownUser">V</allow>
    <allow group="KnownUser">V</allow>
    <allow group="ProjectMember">D</allow>
    <allow group="ProjectAdmin">CR</allow>
</permissions>
<permissions id="limited_view">
    <allow group="UnknownUser">RV</allow>
    <allow group="KnownUser">RV</allow>
    <allow group="ProjectMember">D</allow>
    <allow group="ProjectAdmin">CR</allow>
</permissions>
<permissions id="private">
    <allow group="ProjectMember">D</allow>
    <allow group="ProjectAdmin">CR</allow>
</permissions>
```

This means that if a resource/value is marked as `public`,

- users who are not logged in can view the resource/value
- users who are logged in, but not members of your project, can view the resource/value
- project members can modify and delete the resource/value
- project admins can modify, delete, and change the rights of the resource/value

If you don't want a group to have access at all, leave it out:
If a resource/value is marked as `private`, 
users who are not members of the project have no rights at all, not even view rights.

In addition to the DSP built-in groups, 
[project specific groups](../data-model/json-project/overview.md#groups) are supported as well.
A project specific group name has the form `project-shortname:groupname`:

```xml
<permissions id="discouraged-edge-case">
    <allow group="systematic-tp:testgroupEditors">M</allow>
</permissions>
```


### Using Permissions With the `permissions` Attribute

!!! tip

    Looking for a user-friendly introduction to the permissions system? 
    Head over to the [Permissions Guide](../permissions-guide.md).

Once defined, the permission IDs can be used as `permissions` attribute
in the `<resource>` and `<xyz-prop>` tags.
It is important to note that a resource doesn't inherit its permissions to its properties. 
Each property must have its own permissions. 
So, in the following example, 
the bitstreams don't inherit the permissions from their resource:

```xml
<permissions id="public">
  <allow group="UnknownUser">V</allow>
  <allow group="KnownUser">V</allow>
  <allow group="ProjectMember">D</allow>
  <allow group="ProjectAdmin">CR</allow>
</permissions>
<permissions id="limited_view">
  <allow group="UnknownUser">RV</allow>
  <allow group="KnownUser">RV</allow>
  <allow group="ProjectMember">D</allow>
  <allow group="ProjectAdmin">CR</allow>
</permissions>
<permissions id="private">
  <allow group="ProjectMember">D</allow>
  <allow group="ProjectAdmin">CR</allow>
</permissions>
<resource ...>
    <bitstream permissions="public">images/tree.jpg</bitstream>
    <!-- Logged-in non-project member: full resolution -->
</resource>
<resource ...>
    <bitstream permissions="limited_view">images/tree.jpg</bitstream>
    <!-- Logged-in non-project member: blurred -->
</resource>
<resource ...>
    <bitstream permissions="private">images/tree.jpg</bitstream>
    <!-- Logged-in non-project member: Cannot see the image -->
</resource>
<resource ...>
    <bitstream>images/tree.jpg</bitstream>
    <!-- Logged-in non-project member: full resolution (due to defaults set in JSON) -->
</resource>
```

So if you upload this data, and then log in as `KnownUser`, i.e. a logged-in user who is not member of the project, 
you will see the following:

- `permissions="public"`: `V` rights: Normal view.
- `permissions="limited_view"`: `RV` rights: Blurred image.
- `permissions="private"`: no rights: No view possible.
- `(blank)`: The default from the JSON project file apply: `V` rights: Normal view. 


## Defining the authorships

Every multimedia asset must be accompanied by an authorship,
meaning the natural person who authored the work.
The authorship can be defined in the following way:

```xml
<authorship id="authorship_1">
    <author>Lukas Rosenthaler</author>
</authorship>
<authorship id="authorship_2">
    <author>Nora Ammann</author>
    <author>Johannes Nussbaum</author>
</authorship>
```

These identifiers can later be referenced via the `authorship-id` attribute:

- on the `<bitstream>` and `<iiif-uri>` elements, to describe the author(s) of the multimedia asset;
- on the `<resource>`, `<region>`, `<link>`, `<video-segment>` and `<audio-segment>` elements,
  to describe the author(s) of the resource record itself.

DSP-APP shows the uploading account as the creator, not as the author.
For details, see the [project admin account](../production-account.md#authorship-of-the-data).


## Describing Resources With the `<resource>` Element

A `<resource>` element contains all necessary information to create a resource. It has the following attributes:

- `label` (required): a human-readable, preferably meaningful short name of the resource
- `restype` (required): the resource type as defined within the ontology 
- `id` (required): an arbitrary string providing a unique ID to the resource
  in order to be referenceable by other resources; 
  the ID is only used during the import process 
  and later replaced by the IRI used internally by DSP 
- `permissions` (optional): a reference to a permission ID
- `authorship-id` (optional): a reference to an [`<authorship>`](#defining-the-authorships) ID,
  defining the author(s) of the resource record itself
- `iri` (optional): a custom IRI, used when migrating existing resources (DaSCH-internal only)
- `ark` (optional): a version 0 ARK, used when migrating existing resources. It is not possible 
  to use `iri` and `ark` in the same resource. When `ark` is used, it overrides `iri` (DaSCH-internal only).
- `creation_date` (optional): the creation date of the resource, used when migrating existing resources.
  It must be formatted according to the constraints of 
  [xsd:dateTimeStamp](https://www.w3.org/TR/xmlschema11-2/#dateTimeStamp), 
  which means that the timezone is required, e.g.: `2005-10-23T13:45:12.502951+02:00` (DaSCH-internal only)

A complete `<resource>` element may look as follows:

```xml
<resource label="EURUS015a"
          restype=":Postcard"
          id="238807"
          permissions="private">
   ...
</resource>
```

For every property that the ontology requires, the `<resource>` element contains one property 
element (e.g. `<integer-prop name="property_name>`). The property element contains one or more values.

Example of a property element of type integer with two values:

```xml
<integer-prop name=":hasInteger">
    <integer>4711</integer>
    <integer>1</integer>
</integer-prop>
```

The following property elements exist:

- `<bitstream>`: contains a path to a file (if the resource is a multimedia resource)
- `<iiif-uri>`: contains a URI to an IIIF image server (resource must be a `StillImageRepresentation`)
- `<boolean-prop>`: contains a boolean value
- `<color-prop>`: contains color values
- `<date-prop>`: contains date values
- `<decimal-prop>`: contains decimal values
- `<geometry-prop>`: contains JSON geometry definitions for a region
- `<geolocation-prop>`: contains geographic coordinates
- `<geoname-prop>`: contains [geonames.org](https://www.geonames.org/) location codes
- `<list-prop>`: contains list element labels
- `<integer-prop>`: contains integer values
- `<period-prop>`: contains time period values (not yet implemented)
- `<resptr-prop>`: contains links to other resources
- `<region-preview-prop>`: contains links to Regions rendered as a preview
- `<text-prop>`: contains text values
- `<time-prop>`: contains time values
- `<uri-prop>`: contains URI values


### Resource authorship (`authorship-id` on the resource)

(optional)

The authorship of the resource record itself is set with the `authorship-id` attribute on the resource
element. It is available on `<resource>`, `<region>`, `<link>`, `<video-segment>` and `<audio-segment>`.
It references an [`<authorship>`](#defining-the-authorships) block by its `id`, exactly like the
per-file `authorship-id` on `<bitstream>`/`<iiif-uri>`:

```xml
<authorship id="authorship_1">
    <author>Lotte Reiniger</author>
    <author>Hilma af Klint</author>
</authorship>
...
<resource label="Postcard" restype=":Postcard" id="postcard_1" authorship-id="authorship_1">
    ...
</resource>
```

This is **distinct** from:

- the per-file authorship referenced with the same [`authorship-id`](#bitstream) attribute on
  `<bitstream>`/`<iiif-uri>`, which describes the multimedia asset, not the resource record;
- the project-wide [`default_data_authorship`](../data-model/json-project/overview.md#default_data_authorship)
  set in the project definition file. That field is only a suggestion shown in DSP-APP; it is never applied
  to uploaded data on its own. To actually apply it, set the
  [`use-project-default-resource-authorship`](#the-root-element-knora) attribute on the `<knora>` root
  (most easily via the xmllib option 
  `apply_default_resource_authorship=xmllib.ResourceAuthorshipDefault.PROJECT_DEFAULT`), which fills
  it in for every resource without its own `authorship-id` at `xmlupload`.


### `<bitstream>`

The `<bitstream>` element is used for bitstream data. It contains the path to a bitstream object like an image file, a
ZIP container, an audio file etc. It must only be used if the resource is a `StillImageRepresentation`, an
`AudioRepresentation`, a `DocumentRepresentation` etc.

Notes:

- There is only _one_ `<bitstream>` element allowed per representation.
- The `<bitstream>` element must be the first element.
- If a resource has a `<bitstream>` element, it cannot have a `<iiif-uri>` element.
- By default, the path is relative to the working directory where `uvx dsp-tools xmlupload` is executed in.
  This behavior can be modified with the flag [`--imgdir`](data-file-commands.md#xmlupload).
  If you keep the default,
  it is recommended to choose the project folder as working directory, `my_project` in the example below:

```text
my_project
├── files
│   ├── data_model.json
│   └── data_file.xml   (<bitstream>images/dog.jpg</bitstream>)
└── images
    ├── dog.jpg
    └── cat.jpg
```

```bash
my_project % uvx dsp-tools xmlupload files/data_file.xml
```

Supported file extensions:

| Representation              | Supported formats                                  |
| --------------------------- | -------------------------------------------------- |
| `ArchiveRepresentation`     | ZIP, TAR, GZ, Z, TAR.GZ, TGZ, GZIP, 7Z             |
| `AudioRepresentation`       | MP3, WAV                                           |
| `DocumentRepresentation`    | PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, EPUB         |
| `MovingImageRepresentation` | MP4                                                |
| `StillImageRepresentation`  | JPG, JPEG, PNG, TIF, TIFF, JP2, SVG                |
| `TextRepresentation`        | TXT, CSV, XML, HTM, HTML, XSL, XSD, ODD, RNG, JSON |

For more details, please consult the [API docs](https://docs.dasch.swiss/DSP-API/01-introduction/file-formats/).

Attributes:

- `license` : License URI (optional)
- `copyright-holder` : Name of the copyright holder (optional)
- `authorship-id` : Reference to an `<authorship>` element defined at the top of the file (optional)
- `permissions` : Permission ID (optional)

Example of an image inside a `StillImageRepresentation`:

```xml
<resource restype=":Image" id="image_1" label="image_1">
    <bitstream 
        license="http://rdfh.ch/licenses/cc-by-4.0" 
        copyright-holder="DaSCH" 
        authorship-id="authorship_id_defined_at_the_top">
            postcards/images/EURUS015a.jpg
    </bitstream>
</resource>
```

#### `<placeholder-file>`

A placeholder can be used instead of a real file path when the actual file is not yet available at upload time.
It acts as a temporary stand-in so that resources can be created now and the real file can be provided later.

Instead of a file path as text content, the `<bitstream>` element contains a `<placeholder-file>` child element
with a `type` attribute whose value must match the representation type of the resource.

!!! warning

    Placeholders are only accepted on localhost and test servers.
    Production environments reject resources that contain a placeholder.

The `type` attribute accepts the following values:

| Representation type         | `type` value                |
|-----------------------------|-----------------------------|
| `ArchiveRepresentation`     | `ArchiveRepresentation`     |
| `AudioRepresentation`       | `AudioRepresentation`       |
| `DocumentRepresentation`    | `DocumentRepresentation`    |
| `MovingImageRepresentation` | `MovingImageRepresentation` |
| `StillImageRepresentation`  | `StillImageRepresentation`  |
| `TextRepresentation`        | `TextRepresentation`        |

A file path and a placeholder are mutually exclusive: a `<bitstream>` element must contain either one or the other.

Example of a `MovingImageRepresentation` with a placeholder:

```xml
<resource restype=":Film" id="film_1" label="film_1">
    <bitstream
        license="http://rdfh.ch/licenses/unknown"
        copyright-holder="DaSCH"
        authorship-id="authorship_1">
        <placeholder-file type="MovingImageRepresentation"/>
    </bitstream>
</resource>
```

If you are creating the XML file programmatically via `xmllib`,
use [`PlaceholderFile`](../xmllib-docs/placeholder.md) to pass the placeholder value to `add_file()`.

### `<iiif-uri>`

The `<iiif-uri>` element is used for IIIF image server URIs. 
All versions of the IIIF-API standards are supported.

Notes:

- Only _one_ `<iiif-uri>` element is allowed per `StillImageRepresentation`. 
- If a resource has a `<iiif-uri>` element, it cannot have a `<bitstream>` element.
- Before the upload, `xmlupload` and `ingest-xmlupload` validate each IIIF URI.
  They check the URI syntax and send one request for the `info.json` of the image to the IIIF server.
  The request shows if the image exists and if the server responds.
  If a server refuses access (status code 401, 403 or 429), they do not call that server again.
  The URIs of that server are not checked, and an info message names the server.
  Some servers accept automated requests only from their own network or VPN.
- To skip this check, use `--no-iiif-uri-validation`.

Please consult the official documentation for details regarding the URI syntax:

- [IIIF Image API 1.0](https://iiif.io/api/image/1.0/)
- [IIIF Image API 2.0](https://iiif.io/api/image/2.0/)
- [IIIF Image API 3.0](https://iiif.io/api/image/3.0/)


Attributes:

- `license` : License URI (optional)
- `copyright-holder` : Name of the copyright holder (optional)
- `authorship-id` : Reference to an `<authorship>` element defined at the top of the file (optional)
- `permissions` : Permission ID (optional)

Example of an image inside a `StillImageRepresentation`:

```xml
<resource restype=":Image" id="image_1" label="image_1">
    <iiif-uri 
        license="http://rdfh.ch/licenses/cc-by-4.0" 
        copyright-holder="DaSCH" 
        authorship-id="authorship_id_defined_at_the_top">
            https://iiif.dasch.swiss/0811/1Oi7mdiLsG7-FmFgp0xz2xU.jp2/full/837,530/0/default.jp2
    </iiif-uri>
</resource>
```



### `<boolean-prop>`

The `<boolean-prop>` element is used for boolean values. It must contain exactly one `<boolean>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<boolean>`

The `<boolean>` element must contain the string "true"/"True" or "false"/"False", or the numeral 1 (true) or 0 (false).

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)

Example of a boolean property:

```xml
<boolean-prop name=":hasBoolean">
  <boolean>true</boolean>
</boolean-prop>
```


### `<color-prop>`

The `<color-prop>` element is used for color values. It must contain at least one `<color>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<color>`

The `<color>` element is used to indicate a color value. The color has to be given in web-notation, that is a `#`
followed by 3 or 6 hex numerals.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 color values:

```xml
<color-prop name=":hasColor">
    <color>#00ff66</color>
    <color>#ff00ff</color>
</color-prop>
```


### `<date-prop>`

The `<date-prop>` element is used for date values. It must contain at least one `<date>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<date>`

The `<date>` element contains a DSP-specific date value. It has the following format:

```text
calendar:epoch:yyyy-mm-dd:epoch:yyyy-mm-dd
```

- `calendar`: "GREGORIAN", "JULIAN" or "ISLAMIC" (optional, default: GREGORIAN)
- `epoch`: either "AD", "BC", "BCE" or "CE" (optional, default CE)
- `yyyy`: year with one to four digits (required)
- `mm`: month with one or two digits (optional, e.g. 01, 02, ..., 12)
- `dd`: day with one or two digits (optional, e.g. 01, 02, ..., 31)

Notes regarding precision:

- If the day is omitted, then the precision is month, if also the month is omitted, the precision is year.
- Internally, a date is always represented as a start and end date. 
- If start and end date match, it's an exact date. 
- If start and end date don't match, it's a range.
- If the end date is omitted, 
  it's a range from the earliest possible beginning of the start date
  to the latest possible end of the start date. 
  For example:
    - "1893" will be expanded to a range from January 1st 1893 to December 31st 1893.
    - "1893-01" will be expanded to a range from January 1st 1893 to January 31st 1893.
    - "1893-01-01" will be expanded to a range from January 1st 1893 **to the entire year 1893**.
- **Therefore, a day-precision date should always be written with start and end date:** 
  `GREGORIAN:CE:1893-01-01:CE:1893-01-01`

Notes regarding calendars:

- DSP stores dates using a calendar-independent,
  astronomical representation, and converts between calendars as needed. 
- The Gregorian and Julian calendars have 12 months with 28-31 days each.
- The Islamic calendar has 12 months with 29 or 30 days each.
- Year 1 of the Islamic calendar began in 622 CE in the Julian calendar.
  Years in the Islamic calendar are shorter than years in the Gregorian/Julian calendar,
  so 2025 CE corresponds to 1446 AH (not 1403 AH).
- Eras of the Islamic calendar (AH: Anno Hegirae; BH: Before Hijra) are not supported yet.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 date values:

```xml
<date-prop name=":hasDate">
  <date>GREGORIAN:CE:2014-01-31:CE:2014-01-31</date>
  <date>GREGORIAN:CE:1930-09-02:CE:1930-09-03</date>
</date-prop>
```


### `<decimal-prop>`

The `<decimal-prop>` element is used for decimal values.
It must contain at least one `<decimal>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<decimal>`

The `<decimal>` element contains a decimal number, they must be written with a decimal point `.` as a separator.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 decimal values:

```xml
<decimal-prop name=":hasDecimal">
    <decimal>3.14159</decimal>
    <decimal>2.71828</decimal>
</decimal-prop>
```


### `<geometry-prop>`

The `<geometry-prop>` element is used for a geometric definition of a 2-D region (e.g. a region on an image). It must
contain at least one `<geometry>` element. A `<geometry-prop>` can only be used inside a 
[`<region>` tag](#region). 

Attributes:

- `name`: the only allowed name is `hasGeometry`, because this property is a DSP base property that can only be used in 
  the [`<region>` tag](#region).


#### `<geometry>`

A geometry value is defined as a JSON object. It contains the following data:

- `status`: "active" or "deleted"
- `type`: "circle", "rectangle" or "polygon" (only the rectangle can be displayed in DSP-APP. The others can be 
  looked at in another frontend, e.g. in TANGOH.)
- `lineWidth`: integer number (in pixels)
- `points`: array of coordinate objects of the form `{"x": decimal, "y": decimal}`
- `radius`: coordinate object of the form `{"x": decimal, "y": decimal}`
- In the SALSAH data, there is also a key named `original_index` in the JSON format of all three shapes, but it doesn't 
  seem to have an influence on the shapes that TANGOH displays, so it can be omitted. 

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)

Example:

```xml
<geometry-prop name="hasGeometry">
    <geometry>
        {
            "status": "active",
            "type": "rectangle",
            "lineWidth": 5,
            "points": [
                {"x":0.1,"y":0.7},
                {"x":0.3,"y":0.2}
            ]
        }
    </geometry>
    <geometry>
        {
            "status": "active",
            "type": "circle",
            "lineWidth": 5,
            "points": [{"x":0.5,"y":0.3}],
            "radius": {"x":0.1,"y":0.1}     // vector (0.1, 0.1)
        }
    </geometry>
    <geometry>
        {
            "status": "active",
            "type": "polygon",
            "lineWidth": 5,
            "points": [{"x": 0.4, "y": 0.6},
                       {"x": 0.5, "y": 0.9},
                       {"x": 0.8, "y": 0.9},
                       {"x": 0.7, "y": 0.6}]
        }
    </geometry>
</geometry-prop>
```

The underlying grid is a 0-1 normalized top left-anchored grid. The following coordinate system shows the three shapes
that were defined above:  
![grid-for-geometry-prop](../assets/images/img-xml-grid-for-geometry-prop.png)




### `<geolocation-prop>`

The `<geolocation-prop>` element is used for values that contain a geographic location, i.e. a point on Earth.
It must contain at least one `<geolocation>` element.

This is distinct from `<geoname-prop>`, which references a _named place_ in the geonames.org authority file,
and from `<geometry-prop>`, which describes a region on an _image_.
A resource may legitimately carry both a geoname and a geolocation.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<geolocation>`

An empty element whose attributes give a location as a coordinate reference system, a pair of coordinates
and an optional elevation.

Attributes:

- `crs`: the coordinate reference system (required, see the table below)
- `longitude` and `latitude`: the coordinates, if `crs` is a geographic coordinate reference system
- `easting` and `northing`: the coordinates, if `crs` is a projected coordinate reference system
- `elevation`: the elevation in metres above mean sea level (optional, for every `crs`)
- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Each `crs` takes exactly one pair of coordinates, and both of them are required:

| `crs`   | System                               | Coordinates                                                            |
| ------- | ------------------------------------ | ---------------------------------------------------------------------- |
| `CRS84` | WGS84, i.e. ordinary GPS coordinates | `longitude` -180 to 180, `latitude` -90 to 90                          |
| `LV95`  | Swiss LV95                           | `easting` 2484273.3 to 2837939.88, `northing` 1073150.16 to 1299970.97 |
| `LV03`  | Swiss LV03                           | `easting` 484273.3 to 837939.88, `northing` 73150.16 to 299970.97      |

The coordinates are decimal numbers, e.g. `8.55` or `-0.1275`, written with a dot and without an exponent.
They are stored exactly as written, so `8.550` stays `8.550`.
If your coordinates are in degrees, minutes and seconds,
convert them with [`xmllib.dms_to_decimal_degrees()`](../xmllib-docs/value-converters.md).
To convert between `CRS84` and `LV95`, use
[`xmllib.crs84_to_lv95()` and `xmllib.lv95_to_crs84()`](../xmllib-docs/value-converters.md).

The `elevation` is in metres above mean sea level. The vertical datum is not recorded.
It ranges from -12000 to 9000 inclusive, for every `crs`.
Like the coordinates, it is a decimal number written with a dot and without an exponent, and it is stored exactly as
written.
To give no elevation, omit the attribute: an empty `elevation=""` is rejected.

A missing `crs`, an unsupported `crs`, the wrong pair of coordinates for the `crs`,
coordinates outside its range and an elevation outside its range are all reported before the upload starts.
`EPSG:4326` is not supported: use `CRS84` instead, which is the same datum.

Only points are supported. Lines and areas are not yet accepted.

Example of a property with a location in Zurich and one in Bern:

```xml
<geolocation-prop name=":hasLocation">
    <geolocation crs="CRS84" longitude="8.55" latitude="47.37"/>
    <geolocation crs="CRS84" longitude="7.45" latitude="46.95"/>
</geolocation-prop>
```

Example using Swiss coordinates:

```xml
<geolocation-prop name=":hasFindspot">
    <geolocation crs="LV95" easting="2600000" northing="1200000"/>
</geolocation-prop>
```

Example with an elevation of 408 metres:

```xml
<geolocation-prop name=":hasLocation">
    <geolocation crs="CRS84" longitude="8.55" latitude="47.37" elevation="408"/>
</geolocation-prop>
```


### `<geoname-prop>`

The `<geoname-prop>` element is used for values that contain a [geonames.org](https://www.geonames.org/) ID. 
It must contain at least one `<geoname>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<geoname>`

Contains a valid [geonames.org](https://www.geonames.org/) ID.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with a link to Vienna and one to Basel:

```xml
<geoname-prop name=":hasLocation">
    <geoname>2761369</geoname>
    <geoname>2661604</geoname>
</geoname-prop>
```


### `<integer-prop>`

The `<integer-prop>` element is used for integer values.
It must contain at least one `<integer>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<integer>`

The `<integer>` element contains an integer value, these are whole numbers.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 integer values:

```xml
<integer-prop name=":hasInteger">
    <integer>4711</integer>
    <integer>1</integer>
</integer-prop>
```


### `<list-prop>`

The `<list-prop>` element is used as entry point into a list (list node). List nodes are identified by their `name`
attribute that was given when creating the list nodes (which must be unique within each list!). It must contain at least
one `<list>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)
- `list`: name of the list as defined in the ontology (required)


#### `<list>`

The `<list>` element references a node in a (pull-down or hierarchical) list.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 list values:

```xml
<list-prop list="category" name=":hasCategory">
    <list>physics</list>
    <list>nature</list>
</list-prop>
```

**Referencing Existing List IRIs:**

It is possible to reference existing list IRIs. IRIs can be obtained through API requests or database queries.
Please note that every time a project is created anew, new IRIs are generated.
Therefore, this workflow is intended for projects that already exist on the production server.
To reference the IRI in the XML, 
the `list` attribute must remain empty, but may not be omitted.

```xml
<list-prop name=":hasCategory" list="">
    <list>http://rdfh.ch/lists/0001/uuid</list>
</list-prop>
```


### `<resptr-prop>`

The `<resptr-prop>` element is used to link other resources within DSP. It must contain at least one `<resptr>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<resptr>`

The `<resptr>` element contains either the internal ID of another resource inside the XML or the IRI of an already
existing resource on DSP. 

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with a link to `<resource id="res_1" ...>` 
and a link to `<resource id="res_2" ...>`:

```xml
<resptr-prop name=":hasReferenceTo">
    <resptr">res_1</resptr>
    <resptr>res_2</resptr>
</resptr-prop>
```


### `<region-preview-prop>`

The `<region-preview-prop>` element links a Region (see [`<region>`](#region)) so that the region's
image area is rendered as a standalone preview (a cropped image) on this resource.
It must contain at least one `<region-preview>` element.

Region previews only work with still images: the preview is a crop of the source image, so the linked
Region should be a region of a `StillImageRepresentation`.
In DSP-APP, a Region is called an **"Annotation"**, so this feature appears there as an _annotation preview_.

The property must be defined in the ontology with `super: hasRegionPreview`, `object: RegionPreviewValue`, and
`gui_element: RegionPreview`
(see the [ontology documentation](../data-model/json-project/ontologies.md#property-object-gui_element-gui_attributes)).

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<region-preview>`

The `<region-preview>` element contains either the internal ID of a Region inside the XML or the IRI of an already
existing Region on DSP. The target must be a Region; this is checked by `validate-data` before the upload.
As with any Region (in DSP-APP: **"Annotation"**), a preview only makes sense when that Region belongs to a
still image.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with a region preview pointing to `<resource id="region_1" ...>`:

```xml
<region-preview-prop name=":hasRegionPreview">
    <region-preview>region_1</region-preview>
</region-preview-prop>
```


### `<text-prop>`

The `<text-prop>` element is used for text values. It must contain at least one `<text>` element.
For details about the formatting of the text [see the ontology documentation](../data-model/json-project/ontologies.md#textvalue).

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<text>`

The `<text>` element has the following attributes:

- `encoding` (required)
    - `utf8`: To be used for `SimpleText` and `Textarea` properties.
    - `xml`: To be used for `Richtext` properties. It must follow the XML format as defined by the
  [DSP standard mapping](https://docs.dasch.swiss/DSP-API/03-endpoints/api-v2/text/standard-standoff/).
- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 text values:

```xml
<text-prop name=":hasDescription">
    <text encoding="xml">Probe bei "Wimberger". Lokal in Wien?</text>
    <text encoding="xml">
        <strong>Bold text</strong> and a <a class="salsah-link" href="IRI:obj_0003:IRI">link to an ID</a>.<br/>
        And a <a class="salsah-link" href="http://rdfh.ch/4123/nyOODvYySV2nJ5RWRdmOdQ">link to an IRI</a>.
    </text>
</text-prop>
```

The second text above contains a link to the resource `obj_0003`, which is defined in the same XML file. It also 
contains a link to the resource `http://rdfh.ch/4123/nyOODvYySV2nJ5RWRdmOdQ`, which already exists on the DSP server.

#### `encoding` and `gui_element`

`encoding` must be combined with
`gui_element` ([defined in the ontology](../data-model/json-project/ontologies.md#textvalue))
as follows:

| `gui_element`<br/>(JSON ontology) | `encoding`<br/>(XML data) |
| --------------------------------- | ------------------------- |
| `SimpleText`                      | `utf8`                    |
| `Textarea`                        | `utf8`                    |
| `Richtext`                        | `xml`                     |

Handling of pretty-print whitespaces and newlines:

- encoding `utf8`: 
    - leading and trailing whitespaces are removed
    - multiple spaces are replaced by a single space
    - (multiple) tab stops are replaced by a single space
- encoding `xml`:
    - leading and trailing whitespaces are removed
    - whitespaces and newlines don't have a meaning in XML, so they are removed. 
    - newlines can be created with `<br/>`.
    - whitespaces are kept only inside `<code>` and `<pre>` tags.


#### Examples of correct and incorrect formatting

**`SimpleText`**

_Correct:_

```xml
<text encoding="utf8">Single line.</text>
```

<br/>

The following text will be displayed as follows in the APP: "Leading and trailing spaces will be removed."

```xml
<text encoding="utf8">
      Leading and trailing spaces will be removed.
</text>
```

<br/>

_Incorrect:_

This type of entry will result in a validation error.

```xml
<text encoding="utf8">
      Line breaks
      within a text
      are not allowed.
</text>
```

<br/>

This type of entry is not allowed.

```xml
<text encoding="utf8">
      Markup<br/>is not allowed.
</text>
```

<br/>

**`Textarea`**

_Correct:_

The following text will be displayed as follows in the APP: "Leading and trailing spaces will be removed."

```xml
<text encoding="utf8">
      Leading and trailing spaces will be removed.
</text>
```

<br/>

The line breaks between the two sentences will be preserved and displayed in the APP.

```xml
<text encoding="utf8">
      Leading and trailing spaces will be removed.
      But this line break will stay.
</text>
```

<br/>

_Incorrect:_

This type of entry is not allowed.

```xml
<text encoding="utf8">
      Markup<br/> is not allowed.
</text>
```

<br/>

**`Richtext`**

_Correct:_

The following text will be displayed as follows in the APP: "Leading and trailing spaces will be removed."

```xml
<text encoding="xml">
      Leading and trailing spaces will be removed.
</text>
```

<br/>

The following text will be displayed as a single line in the APP.

```xml
<text encoding="xml">
      Leading and trailing spaces will be removed.
      This newline will be replaced by a single space.
</text>
```

<br/>

This will result in a line break in the APP.

```xml
<text encoding="xml">
      Leading and trailing spaces will be removed.<br/>
      Using this tag will result in a line break.
</text>
```

<br/>

_Incorrect:_

This text should be converted into XML using the DSP standard mapping.

```xml
<text encoding="xml">
      # Markdown Title
      - This type of content
      - Is not allowed
</text>
```

#### Special Characters: Overview

Depending on the encoding of your text,
special characters behave differently.
There are two places where this must be taken into account:

- When a string is passed to 
  [`excel2xml.make_text_prop()`](excel2xml-module.md#special-characters-in-text-properties)
- When a string is written by hand into an XML file

In the tables below,
the second column is the output of the first column,
and the third column is how DSP-APP displays the second column.

Behavior of simple text (`SimpleText`/`Textarea` + `utf8`):

| input to `excel2xml` | XML file      | DSP-APP | Remarks                                      |
| -------------------- | ------------- | ------- | -------------------------------------------- |
| `<`                  | `&lt;`        | &lt;    |                                              |
| `>`                  | `&gt;`        | &gt;    |                                              |
|                      | `<`           | ⛔      | invalid XML                                  |
|                      | `>`           | &gt;    | discouraged by XML standard, but possible    |
| `&`                  | `&amp;`       | &amp;   |                                              |
|                      | `&`           | ⛔      | invalid XML                                  |
| `&gt;`               | ⛔            |         | discouraged: The leading `&` will be escaped |
| `<tag>`              | `&lt;tag&gt;` | `<tag>` | discouraged: Simple text is not rich text    |
|                      | `<tag>`       | ⛔      | forbidden: Simple text is not rich text      |


Behavior of text with markup (`Richtext` + `xml`):

| input to `excel2xml` | XML file               | DSP-APP          | Remarks                                   |
| -------------------- | ---------------------- | ---------------- | ----------------------------------------- |
| `<`                  | `&lt;`                 | `&lt;`           |                                           |
| `>`                  | `&gt;`                 | &gt;             |                                           |
|                      | `<`                    | ⛔               | invalid XML                               |
|                      | `>`                    | &gt;             | discouraged by XML standard, but possible |
| `&lt;`               | `&lt;`                 | &lt;             |                                           |
| `&gt;`               | `&gt;`                 | &gt;             |                                           |
| `&`                  | `&amp;`                | &                |                                           |
|                      | `&`                    | ⛔               | invalid XML                               |
| `&amp;`              | `&amp;`                | &                |                                           |
| `<em>text</em>`      | `<em>text</em>`        | _text_           |                                           |
| `unclosed <tag>`     | `unclosed &lt;tag&gt;` | `unclosed <tag>` |                                           |
|                      | `&lt;not a tag&gt;`    | `<not a tag>`    |                                           |
| `&nbsp;`             | ` `                    | ` `              | <!-- markdownlint-disable-line MD038 -->  |
|                      | `&nbsp;`               | ⛔               | invalid XML                               |


#### Special Characters: Rules

From the systematic analysis above, 
the following rules can be derived:

For input of excel2xml:

- Simple text: Don't use HTML escape sequences.
- Simple text: Don't use tags. (Mathematical comparisons with `<>` are allowed).
- Rich text: The special characters `<`, `>` and `&` are only allowed to construct a tag.
- Rich text: If tags are used, they must result in well-formed XML.
- Rich text: HTML escape sequences can be freely used.

If you write an XML file by hand:

- Simple text: The special characters `<`, `>` and `&` must be escaped.
- Simple text: Don't use tags. (Mathematical comparisons with `<>` are allowed).
- Rich text: The special characters `<`, `>` and `&` must be escaped if they are not part of a valid HTML tag.


### `<time-prop>`

The `<time-prop>` element is used for time values in the Gregorian calendar. 
It must contain at least one `<time>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<time>`

The `<time>` element represents an exact datetime value 
in the form [xsd:dateTimeStamp](https://www.w3.org/TR/xmlschema11-2/#dateTimeStamp), 
which is defined as `yyyy-mm-ddThh:mm:ss.sssssssssssszzzzzz`. 
The following abbreviations describe this form:

- `yyyy`: a four-digit numeral that represents the year. The value cannot start with a minus (-) or a plus (+) sign.
  0001 is the lexical representation of the year 1 of the Common Era (also known as 1 AD). The value cannot be 0000. 
  The calendar is always the Gregorian calendar.
- `mm`: a two-digit numeral that represents the month
- `dd`: a two-digit numeral that represents the day
- `hh`: a two-digit numeral representing the hours. Must be between 0 and 23
- `mm`: a two-digit numeral that represents the minutes
- `ss`: a two-digit numeral that represents the seconds
- `ssssssssssss`: If present, a 1-to-12-digit numeral that represents the fractional seconds (optional)
- `zzzzzz`: represents the time zone (required).

Each part of the datetime value that is expressed as a numeric value is constrained to the maximum value within the 
interval that is determined by the next higher part of the datetime value.
For example, the day value can never be 32 and cannot be 29 for month 02 and year 2002 (February 2002).

The timezone is defined as follows:

- A plus (+) or minus (-) sign that is followed by hh:mm:
    - `+`: Indicates that the specified time instant is in a time zone 
      that is ahead of the UTC time by hh hours and mm minutes.
    - `-`: Indicates that the specified time instant is in a time zone 
      that is behind UTC time by hh hours and mm minutes.
    - `hh`: a two-digit numeral (with leading zeros as required) that represents the hours. 
       The value must be between -14 and +14, inclusive.
    - `mm`: a two-digit numeral that represents the minutes. 
      The value must be zero when hh is equal to 14.
- Z: The literal Z, which represents the time in UTC (Z represents Zulu time, which is equivalent to UTC). 
  Specifying Z for the time zone is equivalent to specifying +00:00 or -00:00.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 time values:

```xml
<time-prop name=":hasTime">
    <time>2019-10-23T13:45:12Z</time>
    <time>2009-10-10T12:00:00-05:00</time>
</time-prop>
```


### `<uri-prop>`

The `<uri-prop>` represents a [Uniform Resource Identifier](https://en.wikipedia.org/wiki/Uniform_Resource_Identifier).
It must contain at least one `<uri>` element.

Attributes:

- `name`: name of the property as defined in the ontology (required)


#### `<uri>`

The `<uri>` element contains a syntactically valid URI.

Attributes:

- `permissions`: Permission ID (optional)
- `comment`: a comment for this specific value (optional)
- `order`: display order relative to other values of the same property (optional, see [Value Order](#value-order))

Example of a property with 2 URI values:

```xml
<uri-prop name=":hasURI">
    <uri>http://www.groove-t-gang.ch</uri>
    <uri>http://dasch.swiss</uri>
</uri-prop>
```


## DSP Base Resources and Base Properties to Be Used Directly in the XML File

There is a number of base resources and base properties from which no subclasses can be derived in a project ontology. 
They are directly available in the XML data file. 
Please have in mind that built-in names of the knora-base ontology
must be used without prepended colon.  
See also [the related part of the JSON project documentation](../data-model/json-project/caveats.md#dsp-base-resources-and-base-properties-to-be-used-directly-in-the-xml-file)


### `<region>`

A `<region>` resource defines a region of interest (ROI) in an image. It must have the following predefined properties:

- `hasColor` (1)
- `isRegionOf` (1)
- `hasGeometry` (1)
- `hasComment` (0-n)

`isRegionOf` links the region to the resource it belongs to.
Regions delimit a 2-D area with pixel coordinates, so they are only meaningful on a still image:
DSP-APP renders regions on `StillImageRepresentation` resources only.
`validate-data` accepts any `Representation` as the target (mirroring the DSP-API's `isRegionOf`
constraint), but region rendering only works for still images.

!!! note "Region vs. Annotation"

    In DSP-APP, a `<region>` is displayed under the label **"Annotation"** of an image,
    even though it is in fact a region of interest.
    "Region" (the term used by the DSP-API backend and dsp-tools, i.e. `knora-base:Region`)
    and "Annotation" (the term used in the DSP-APP user interface) denote the same entity.

Example:

```xml
<region label="Rectangle in image" id="region_0">
    <color-prop name="hasColor">
        <color>#5d1f1e</color>
    </color-prop>
    <resptr-prop name="isRegionOf">
        <resptr>img_1</resptr>
    </resptr-prop>
    <geometry-prop name="hasGeometry">
        <geometry>
            {
                "status": "active",
                "type": "rectangle",
                "lineWidth": 5,
                "points": [
                    {"x":0.1,"y":0.7},
                    {"x":0.3,"y":0.2}
                ]
            }
        </geometry>
    </geometry-prop>
    <text-prop name="hasComment">
        <text encoding="utf8">This is a rectangle-formed region of interest.</text>
    </text-prop>
</region>
```

More details about the `<geometry-prop>` are documented [here](./xml-data-file.md#geometry-prop).

Technical note: A `<region>` is in fact a `<resource restype="Region">`. But it is mandatory to use the 
shortcut, so that the XML file can be validated more precisely.


### `<link>`

`<link>` is a resource linking together several other resources of different classes. It must have the following 
predefined properties:

- `hasComment` (0-n)
- `hasLinkTo` (1-n)

Example:

```xml
<link label="Link between three resources" id="link_obj_0">
    <text-prop name="hasComment">
        <text encoding="utf8">
            A link object can link together an arbitrary number of resources from any resource class.
        </text>
    </text-prop>
    <resptr-prop name="hasLinkTo">
        <resptr>doc_001</resptr>
        <resptr>img_obj_5</resptr>
        <resptr>audio_obj_0</resptr>
    </resptr-prop>
</link>
```

Technical note: A `<link>` is in fact a `<resource restype="LinkObj">`. But it is mandatory to use the 
shortcut, so that the XML file can be validated more precisely.


### `<video-segment>` and `<audio-segment>`

`<video-segment>` and `<audio-segment>` represent sections of an audio/video file. 
They can have the following predefined properties:

| prop name          | cardinality | prop type          |
| ------------------ | ----------- | ------------------ |
| `isSegmentOf`      | 1           | link               |
| `hasSegmentBounds` | 1           | interval           |
| `hasTitle`         | 0-1         | text (unformatted) |
| `hasComment`       | 0-n         | text (formatted)   |
| `hasDescription`   | 0-n         | text (formatted)   |
| `hasKeyword`       | 0-n         | text (unformatted) |
| `relatesTo`        | 0-n         | link               |

Please be aware that the properties have to be provided in exactly this order. 
It is possible to leave out optional properties, but the present ones must fit the order.

Example:

<!-- markdownlint-disable MD013 -->

```xml
<video-segment label="Video Segment" id="video_segment_1">
    <isSegmentOf>video_thing_1</isSegmentOf>
    <!-- The segment bounds must be entered in seconds. Decimal (for fractions of a second) are allowed, e.g. `1.4`-->
    <hasSegmentBounds segment_start="600" segment_end="1200"/> <!-- from 0h 10min 00s to 0h 20min 00s -->
    <hasTitle>Title of video segment</hasTitle>
    <hasComment><strong>Comment</strong> of video segment</hasComment>
    <hasDescription><strong>Description</strong> of video segment</hasDescription>
    <hasKeyword>Keyword of video segment</hasKeyword>
    <relatesTo>audio_segment_1</relatesTo>
</video-segment>
```

<!-- markdownlint-enable MD013 -->

Allowed attributes in these property tags: `permissions`, `comment`. 
Example: `<hasTitle permissions="private" comment="Comment to my title">Title of video segment</hasTitle>`

Technical notes: 

- `<video-segment>` / `<audio-segment>` are in fact a 
  `<resource restype="VideoSegment">` / `<resource restype="AudioSegment">`. 
  But it is mandatory to use the shortcut, so that the XML file can be validated more precisely.
- `isSegmentOf` is a knora-base super-property that cannot be used directly. 
  In the background, DSP-TOOLS converts it to `isVideoSegmentOf` / `isAudioSegmentOf`.


## Value Order

The optional `order` attribute on value elements specifies the position at which a value is displayed in the DSP app,
relative to other values of the same property on the same resource.

Without the `order` attribute, the display order of values is not guaranteed.
Use `order` when a consistent, meaningful display sequence matters.

<!-- markdownlint-disable MD036 -->

**Rules**

- The attribute is optional.
  If omitted for all values of a property, display order is not guaranteed.
- If `order` is specified for any value of a property within a resource,
  it **must** be specified for all values of that property within the same resource.
- The values must form a complete sequence starting at `0` with no gaps:
  `0, 1, 2` is valid; `0, 2` or `1, 2` are not.
- The values must be unique within the same property of a resource.
- `order` is scoped per property per resource:
  different resources, or different properties on the same resource, may reuse the same numbers.

**Limitations**

The `order` attribute is not applicable to:

- **Boolean values**: a boolean property can only hold one value, so ordering is not meaningful.
- **DSP built-in resources** (`<region>`, `<link>`, `<video-segment>`, `<audio-segment>`).

**Example**

```xml
<resource label="Ordered values" restype=":MyClass" id="res_1">
    <text-prop name=":hasText">
        <text encoding="utf8" order="0">First entry</text>
        <text encoding="utf8" order="1">Second entry</text>
        <text encoding="utf8" order="2">Third entry</text>
    </text-prop>
</resource>
```

<!-- markdownlint-enable MD036 -->

## Complete Example

DaSCH provides you with the `daschland-scripts` repo,
an example repository that contains everything which is necessary to create a project and upload data.
It also contains an XML file [here](https://github.com/dasch-swiss/daschland-scripts/tree/main/data/output).
([Direct download link](https://raw.githubusercontent.com/dasch-swiss/daschland-scripts/refs/heads/main/data/output/data_daschland.xml))
