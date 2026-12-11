---
status: proposed
date: 2026-11-11
---

# Interface of `create` in `dsp-vre`

!!! warning "Replaced"

    `set_up_project` and `add_to_project` do not exist. Each operation writes one kind of item,
    and the caller calls them in order. See [Set up a project](user/workflows/set-up-project.md).

## Summary

This document proposes the input dataclasses for the `create` operation in `dsp-vre`.
For each dataclass, it gives the intent, the code and the related keys of the JSON project file.
The principles come from the [ADR for the public interface](developers/adr/0001-public-interface.md).
The steps of `create` are in [dsp-vre-to-tools-map.md](../../../docs/dsp-tools-split/dsp-vre-to-tools-map.md).
The sections follow the order of the domains in the ADR.

## Design Rules

The dataclasses follow these rules:

1. A dataclass shows only fields that the user can or must fill.
2. The types make each object structurally sound. The factories help the user to build correct objects.
3. The names do not use `dsp-tools` terms or old `knora` terms.
4. The names describe the intent, for example they do not refer to the GUI ontology.
5. The names use the DaSCH domain terms, for example "data model" and "compound object".
6. "Permissions" is the term for the VRE. "Access rights" is reserved for the future archive.

The code follows these conventions:

- All dataclasses are `frozen=True, kw_only=True`. Optional fields have a default.
- Collections are tuples. An empty tuple is the default, not `None`.
- The public types contain no `Mapping`, `dict` or `list`.
- References are typed objects, for example `ClassName`, not strings.
  Names and identifiers of one item stay strings, for example a username or a shortcode.
  A class and a property are the exception: their name is a `ClassName` or a `PropertyName` with the data model.
- Multilingual texts have their own class, for example `Label`.
- Variants are a union of dataclasses with a type alias, one dataclass for each variant.
  Each variant has only the fields that it needs. There is no inheritance.
- Enums are only for a small closed set without data, for example `CardinalityNumber`.
  Enums are plain `Enum`, not `StrEnum`. The mapping to server values is internal.
- Each dataclass that the user of the package builds has a factory function.
  The factory is the documented way to build an object.
  `dsp-vre` builds the internal dataclasses itself, for example `ProjectInput`, thus they have no factory.
  The dataclasses are the types for annotations and for `match`.
- A factory is a function in a module that acts as a namespace, for example `properties.integer`.
  It is not a class method, because a class method shows the name of the dataclass again.
- The dataclasses and enums are in a `models/` package. The factories and operations are in the module above it,
  for example `ClassName` in `models/names.py` and `class_name` in `names.py`. A module never mixes both.
  The name of a factory matches the name of its dataclass, for example `properties.integer` and `IntegerProperty`.
- The parameters of a factory are keyword-only. Their names and defaults are the fields of the dataclass.
  A unit test checks this for each factory.
  The factory of a class or a property takes `data_model` and `name`, and builds the field `name` from them.
- A factory accepts any sequence for a tuple field, for example a list, and converts it to a tuple.
  A single string raises `TypeError`, because a string is also a sequence of characters.

### Validation

The checks have three steps:

1. `__post_init__` checks the Python types when the object is built. A wrong type raises `TypeError`.
   It is the only code that raises.
2. `validate()` of each dataclass checks its domain rules. It returns a tuple of `ProblemDetails`.
3. Each action checks the complete input. For this, it gets the items of the project from the server.
   This check finds the references that do not resolve and the other problems across items.

`__post_init__` lists all fields with a wrong type in one `TypeError`. A `bool` is not an `int`.

`validate()` of an object includes the problems of its texts, its own name, its external mappings and its restricted view.
It does not check the references to other items, for example `project_super_classes` or the cardinalities.
The check on the complete input reports a reference that does not resolve.

`check_complete_input(project_input, existing=...)` in `complete_input.py` is the check on the complete input.
`ProjectInput` holds the input of the action. `ExistingItems` holds the items of the project on the server.
`dsp-vre` builds both dataclasses itself.
A reference resolves to an item of the input or to an item in `ExistingItems`.
The check also reports these problems across items:

- Two items of one kind with the same name, for example two classes `biblio:Book`, as `DuplicateName`.
- A class or a property that inherits from itself, directly or not, as `CircularInheritance`.
- The rules across items in the sections of the domains.
- A feature that the interface has, but that `dsp-vre` cannot write yet, as `NotSupportedYet`.
  See [Not Supported Yet](#not-supported-yet).

If there are problems, the action returns `Failure` with all problems and writes nothing.
`set_up_project(..., dry_run=True)` runs all checks and writes nothing.
Runtime conditions are also a result, not an exception (ADR principle 11):

- `connect()` returns a `Failure` for bad credentials or an unreachable server.
- An error of the server before the first write is a `Failure`, and nothing is written.
  For example, a user who is not a system admin cannot read the users of the server, and each run reads them.
- If the server rejects an item during the writes, the result has a `RejectedByServer` problem for the item.
- Any other error of the server during the writes stops the run. The result is a `PartialSuccess`
  with the items of the complete steps and one problem: `ServerUnreachable` for a lost connection,
  `RejectedByServer` with the message of the server for each other error.
  `add_to_project()` with the same input adds the missing items.

One `ProblemDetails` holds one issue of one object. An object with several issues has several `ProblemDetails` objects:

```python
@dataclass(frozen=True, kw_only=True)
class ProblemDetails:
    detail: ProblemType  # what is wrong
    context: Context | None = None  # where it is

    def to_string(self) -> str: ...
    def to_dict(self) -> dict[str, Any]: ...
```

`ProblemType` is a union of one dataclass for each kind of problem, for example `AlreadyExists()` or
`FileVisibilityInPrivateProject(file_visibility=FileVisibility.PUBLIC)`.
Each dataclass holds the values that describe the problem.
Its `to_string()` gives the message, and its `to_dict()` gives the values and the name of the kind as `type`.
A union lets `dsp-tools` check with `match` that it handles each kind.

`Context` is a `Protocol` with `to_string()` and `to_dict()`.
Each kind of object has its own context, for example `ProjectContext(shortcode="0854")`.
The name of a class or a property is its context, for example `ClassName(data_model="biblio", name="Book")`.
Its `to_string()` gives the prefixed name, for example `biblio:Book`. Its `to_dict()` gives both fields.
`to_dict()` gives an enum as its name and a nested name as a dict. Other values keep their type:

```python
problem = ProblemDetails(
    detail=FileVisibilityInPrivateProject(file_visibility=FileVisibility.PUBLIC),
    context=ClassName(data_model="biblio", name="Page"),
)
problem.to_string()
# "biblio:Page: The file visibility is PUBLIC, but the project is private."
problem.to_dict()
# {"detail": {"file_visibility": "PUBLIC", "type": "FileVisibilityInPrivateProject"},
#  "context": {"data_model": "biblio", "name": "Page"}}
```

A context holds only the fields that identify its object. It has no parent and no other object.
The data model of a class or a property is part of its identity, not a parent.
`as_context()` of an object returns its context.

An object without a context of its own, for example `Label` or `Cardinality`, gets the context of its owner:
`validate(parent)` uses the context of the owner unchanged. Without `parent`, the problems have no context.
If a problem is about another object, the detail names it.
For example, a duplicate cardinality has the class as context, and `DuplicateCardinality.property_name` names the property.
The project settings and a project membership have no shortcode, thus `validate(parent)` takes the project context.
It builds `LegalSettingsContext`, `PermissionSettingsContext` or `MembershipContext` from it.

The problems are always a flat tuple. No `ProblemDetails` contains other problems.
`sort_problems()` sorts them by the context, then by the detail.
The contexts sort first by their kind, in the order of the set-up, then by their fields.
A problem without context comes first.

### Formats

`validate()` checks the formats of the JSON project file of `dsp-tools`.
`InvalidFormat(field, value)` reports a value that does not match its pattern.
`EmptyValue(field)` reports a string with only whitespace. A `None` is not empty.

| Field                                                                   | Rule                                              | Problem            |
|-------------------------------------------------------------------------|---------------------------------------------------|--------------------|
| `data_model` and `name` of `ClassName` and `PropertyName`               | NCName: `[a-zA-Z_][\w.-]*`                        | `InvalidFormat`    |
| `DataModel.name`, `Project.shortname`                                   | NCName                                            | `InvalidFormat`    |
| `Project.shortcode`                                                     | 4 hexadecimal digits in upper case                | `InvalidShortcode` |
| `User.username`                                                         | 3 to 50 characters of `[a-zA-Z0-9._-]`, see below | `InvalidFormat`    |
| `User.email`                                                            | The email pattern of the JSON project file        | `InvalidFormat`    |
| `ExternalIri.iri`                                                       | Starts with `http://` or `https://`               | `InvalidFormat`    |
| `Group.name`                                                            | `[-\w .]+`                                        | `InvalidFormat`    |
| Other strings, for example `DataModel.label` or each `Project.keywords` | Not empty                                         | `EmptyValue`       |

A username does not start or end with `.`, `_` or `-`, and does not have two of them in sequence.

## Operations

Each domain has its own operations, named by their intent:

Each operation needs exactly one right (ADR principle 10).

| Domain                  | Operation                          | Right         |
|-------------------------|------------------------------------|---------------|
| Projects                | `create_project`                   | System admin  |
| Projects                | `set_up_project`, `add_to_project` | System admin  |
| Projects                | `set_legal_settings`               | Project admin |
| Permissions             | `set_permission_settings`          | Project admin |
| Permissions             | `add_user`, `add_membership`       | System admin  |
| Permissions             | `add_group`                        | Project admin |
| Data Model              | `add_data_model`                   | Project admin |
| Controlled Vocabularies | `add_controlled_vocabulary`        | Project admin |

`set_up_project`, `add_to_project`, `add_user` and `add_membership` read all users of the server,
to find the users that exist. DSP-API gives this list only to a system admin.

Each operation needs a `Session`. `connect()` returns it, or a `Failure`:

```python
match connect(server="https://api.dasch.swiss", email="...", password="..."):
    case Connected(session=session):
        ...
    case Failure(problems=problems):  # for example bad credentials or an unreachable server
        ...
```

Two aggregate operations write many items in one call.
`set_up_project` sets up a new project:

```python
result = set_up_project(
    session,
    project=projects.project(shortcode="0854", shortname="daschland", ...),
    legal_settings=legal.settings(...),
    permission_settings=project_permissions.settings(...),
    controlled_vocabularies=(controlled_vocabulary_1,),
    data_models=(data_model_1, data_model_2),
    classes=(...),
    properties=(...),
    groups=(...),
    users=(...),
    memberships=(...),
    dry_run=False,  # True: run all checks, write nothing
    on_progress=None,  # optional callback that gets a ProgressEvent
)
```

`add_to_project` adds items to a project that exists.
It takes the shortcode instead of the project. All other parameters are the same and optional:

```python
result = add_to_project(session, shortcode="0854", classes=(...), properties=(...))
```

The two operations have these rules for an existing project:

- `set_up_project` expects that the project does not exist.
  If it exists, the result is a `Failure` with `AlreadyExists` on the project, and nothing is written.
- `add_to_project` expects that the project exists.
  If it does not exist, the result is a `Failure` with `NotFound` on the project, and nothing is written.
- `dsp-vre` does not decide between the two. The caller selects the operation, for example after a `Failure`.

`on_progress` gets a `ProgressEvent` for each step and for each item.
The steps are a `ProgressStep` enum, in the order of the writes:
`VALIDATION`, `PROJECT`, `CONTROLLED_VOCABULARIES`, `GROUPS`, `USERS`, `MEMBERSHIPS`,
`DATA_MODELS`, `CLASSES`, `PROPERTIES`, `CARDINALITIES` (one item for each class with cardinalities)
and `PERMISSIONS` (one item).
`PROJECT` includes the legal settings.
`VALIDATION` has one item: the complete input. An item that exists counts as done.
A step with no items in the input sends no events.

```python
type ProgressEvent = StepStarted | ItemDone | StepFinished

StepStarted(step: ProgressStep, total: int)  # before the first item of a step
ItemDone(step: ProgressStep, done: int, total: int)  # after each item
StepFinished(step: ProgressStep)  # after the last item. A caller can ignore it and use done == total
```

A progress event does not name the item. The result names the created and skipped items.
[create-usage.md](create-usage.md) shows how `dsp-tools create` uses the events.

The aggregate has these advantages:

- `dsp-vre` knows the order of the steps, not `dsp-tools`.
- `dsp-vre` checks the references across domains before the first write.
- The call has one progress stream and one result.

An operation for one kind of item fails if the item exists.
The exceptions are `add_user` and `add_membership`.
They skip a user or a membership that exists, as `add_to_project` does.
`add_to_project` adds items only. It skips each item of the input that exists on the server, and does not change it:

- A data model that exists is skipped. Its new classes and properties of the input are added, with their cardinalities.
- A class or a property that exists is skipped. A class that exists gets no cardinalities.
- A controlled vocabulary that exists is skipped with all its nodes.
- A group that exists is skipped.
- A user exists if a user on the server has its username or its email. It is skipped.
- A membership of a user that is a member of the project is skipped, with its role and its groups.
  The membership step reads the user IRIs from the server.
  Thus a membership can name a user that is not in the input. Its user must be on the server.
- The legal settings and the permission settings of the input are skipped.
  The overrules of the new private items and files are added (see [Permissions](#permissions)).

To change an item that exists is an update. The update operations are separate and are not in this document.
`set_up_project` skips only the users that exist on the server, because a user exists without a project.
The result reports the skipped items (ADR principle 7).

Each operation returns a `Result`:

```python
type Result = Success | PartialSuccess | Failure

Success(created: tuple[CreatedItem, ...] = (), skipped: tuple[SkippedItem, ...] = ())
PartialSuccess(created: ..., skipped: ..., failed: tuple[ProblemDetails, ...])
Failure(problems: tuple[ProblemDetails, ...])
```

`CreatedItem` and `SkippedItem` identify the item by a `Context`, the same as a `ProblemDetails`:

```python
@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    context: Context


SkippedItem(context=ClassName(data_model="biblio", name="Book"))
```

A created class is one `CreatedItem`, not one item for each of its cardinalities.
The result lists the items in the order of the writes.
An item without an IRI of its own has the IRI of its owner:
the legal settings and the permission settings have the project IRI, and a membership has the user IRI.
If the server rejects a data model, the run writes no classes, properties and cardinalities of it.
The problem of the data model is the only problem for them.

An operation has no resume. If the user stops a run, for example with Ctrl-C, the exception goes to the caller.
`add_to_project()` with the same input continues an interrupted run, because it adds the items that are missing.
Only the cardinalities of a class are not completed: if the run stopped after it created a class and before it added
the cardinalities of the class, `add_to_project()` skips the class. An update operation adds the missing cardinalities.
`allowed_operations(session, shortcode=...)` returns the operations that the current user can do, or a `Failure`.

The names of the operations are working names.

Not in this document:

- Data: `xmlupload` creates data, not `create`.

## Shared Types

### Language, Label and Comment

`Language` is the closed set of languages that DSP supports.

`Label` holds a maximum of one label for each language.
`Comment` and `Description` have the same fields as `Label`.
`validate()` checks that there is a minimum of one language and no empty string.
A string with only whitespace counts as empty.

A comment is optional, as in `dsp-tools` today.
If `dsp-tools` wants stricter rules, it checks them before it calls `dsp-vre`.

```python
class Language(Enum):
    EN = auto()
    DE = auto()
    FR = auto()
    IT = auto()
    RM = auto()


@dataclass(frozen=True, kw_only=True)
class Label:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None


Label(en="Book", de="Buch")
```

| JSON project file              | Proposed field                  |
|--------------------------------|---------------------------------|
| `labels: {"en": "..."}`        | `Label(en="...")`               |
| `comments: {"en": "..."}`      | `Comment(en="...")`             |
| `descriptions: {"en": "..."}`  | `Description(en="...")`         |
| Language code as a free string | Field of `Label`, or `Language` |

### Names and References

The user refers to items by their local names (ADR principle 4).
A class or a property has a name with its data model. The name identifies the item and refers to it from other items:

```python
@dataclass(frozen=True, kw_only=True)
class ClassName:
    data_model: str
    name: str


@dataclass(frozen=True, kw_only=True)
class PropertyName:
    data_model: str
    name: str


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyRef:
    name: str


@dataclass(frozen=True, kw_only=True)
class ExternalIri:
    iri: str
```

The other references are also typed objects.
The typed names and references have these advantages:

- A malformed reference fails when the object is built.
- The type checker finds a class where a property is necessary.
- A copy of a data model under a new name can change each reference safely.

A helper binds the name of the data model:

```python
biblio = names("biblio")

biblio.cls("Book")  # ClassName(data_model="biblio", name="Book")
biblio.prop("hasAuthor")  # PropertyName(data_model="biblio", name="hasAuthor")
```

The factories of a data model, a class and a property take the name object as the first parameter.
Thus, the name of a data model is in one place, and a copy under a new name changes one line:

```python
data_models.data_model(biblio, label="Bibliography")
properties.text_one_line(biblio.prop("title"), label=Label(en="Title"))
classes.plain(biblio.cls("Book"), label=Label(en="Book"))
```

A vocabulary belongs to the project, thus `ControlledVocabularyRef` has no data model.
A user reference and a group reference are the name only.

`dsp-vre` has no prefixes.
`dsp-tools` uses the `prefixes` of the JSON project file to change prefixed external names into full IRIs.

## Projects

### Project

A system admin creates the project.
`Project` holds the identity and the description of the project.
It holds only what the creation of the project needs.
The legal settings and the project permission settings need only a project admin, thus they are separate.

```python
@dataclass(frozen=True, kw_only=True)
class Project:
    shortcode: str
    shortname: str
    longname: str
    description: Description  # the server requires a description
    keywords: tuple[str, ...] = ()
```

The factories build the project:

```python
projects.project(
    shortcode="0854",
    shortname="daschland",
    longname="Daschland",
    description=Description(en="A project", de="Ein Projekt"),
    keywords=["art", "history"],
)
```

Embargo and archive access rights need support in DSP-API first. They are not in this interface.

### Legal Information

A project admin sets the legal information.
`ProjectLegalSettings` is separate from `Project`.

`License` is the closed set of licenses that the server supports.
`License` needs an update with each API version that changes the licenses.

```python
class License(Enum):
    CC_BY_4_0 = auto()
    CC_BY_SA_4_0 = auto()
    # ... one member for each license of the server


@dataclass(frozen=True, kw_only=True)
class ProjectLegalSettings:
    enabled_media_licenses: tuple[License, ...] = ()
    data_license: License | None = None
    data_copyright_holder: str | None = None
    default_data_authorship: tuple[str, ...] = ()
```

The factory builds the legal settings:

```python
legal.settings(
    enabled_media_licenses=[License.CC_BY_4_0, License.CC_BY_SA_4_0],
    data_license=License.CC_BY_4_0,
    data_copyright_holder="University of Basel",
    default_data_authorship=["Hilma af Klint"],
)
```

The creation of the project sends no licenses. The server then enables the DaSCH recommended licenses.
`set_legal_settings` then enables the licenses in `enabled_media_licenses`.
`validate()` reports `DataLicenseNotEnabled` if `data_license` is not in `enabled_media_licenses`.
If `enabled_media_licenses` is empty, the server enables its recommended licenses. Thus, `validate()` does not check it.
The server accepts only a `data_copyright_holder` that is in the allowed copyright holders of the project.
Thus, `set_legal_settings` adds it to the allowed copyright holders first.

| JSON project file (`project`)                                      | Proposed field                                |
|--------------------------------------------------------------------|-----------------------------------------------|
| `shortcode`, `shortname`, `longname`, `keywords`                   | `Project`: same names                         |
| `descriptions: {"en": "..."}`                                      | `Project.description`                         |
| `default_permissions`                                              | `ProjectPermissionSettings.visibility`        |
| `enabled_licenses`                                                 | `ProjectLegalSettings.enabled_media_licenses` |
| `data_license`, `data_copyright_holder`, `default_data_authorship` | `ProjectLegalSettings`: same names            |
| License as a free string                                           | `License`                                     |

## Users and Permissions

### Project Permission Settings

A project admin sets the project permission settings.
`ProjectPermissionSettings` is separate from `Project`.

`visibility=Visibility.PRIVATE` makes all data of the project private.
On the server, it is a project-wide default permission.
It is the approximation of a private project until DSP-API supports private projects.
See [Permissions](#permissions).

`restricted_view` sets how a file with `FileVisibility.LIMITED_VIEW` is shown.
`None` keeps the server default, a square of 128 pixels.
A restricted view without a class with `LIMITED_VIEW`, or in a private project, is valid. It has no effect.

```python
@dataclass(frozen=True, kw_only=True)
class RestrictedPercent:
    percent: int  # 1 to 99


@dataclass(frozen=True, kw_only=True)
class RestrictedSquare:
    max_pixels: int  # more than 0


@dataclass(frozen=True, kw_only=True)
class Watermark: ...


type RestrictedView = RestrictedPercent | RestrictedSquare | Watermark


@dataclass(frozen=True, kw_only=True)
class ProjectPermissionSettings:
    visibility: Visibility = Visibility.PUBLIC
    restricted_view: RestrictedView | None = None
```

The factories build the settings:

```python
project_permissions.settings(visibility=Visibility.PRIVATE)
project_permissions.settings(restricted_view=restricted_view.percent(percent=10))
project_permissions.settings(restricted_view=restricted_view.square(max_pixels=512))
project_permissions.settings(restricted_view=restricted_view.watermark())
```

`validate()` checks these rules:

- `RestrictedPercent.percent` is from 1 to 99.
- `RestrictedSquare.max_pixels` is more than 0.

| JSON project file (`project`) | Proposed field                              |
|-------------------------------|---------------------------------------------|
| `default_permissions`         | `ProjectPermissionSettings.visibility`      |
| Not available                 | `ProjectPermissionSettings.restricted_view` |

### User

`User` is a person who can log in.
`dsp-vre` always gets a password.
If the JSON project file has no password, `dsp-tools` reads it from the environment variable `DSP_USER_PASSWORD`.
`add_user` skips a user whose username or email is on the server. The result reports it as a `SkippedItem`.

```python
@dataclass(frozen=True, kw_only=True)
class User:
    username: str
    email: str
    given_name: str
    family_name: str
    password: str
    language: Language = Language.EN
```

### Group

`Group` is a custom group of the project, as in `dsp-tools` today.
A group has members only. A visibility does not refer to a group.
Permission levels on groups are future work (ADR principle 9).

```python
@dataclass(frozen=True, kw_only=True)
class Group:
    name: str
    description: Description  # the server requires a description
```

### Project Membership

`ProjectMembership` connects a user to the project.
`validate()` reports a group that occurs more than once as `DuplicateName`.
The check on the complete input reports a user or a group that does not resolve.
`add_membership` is `add_to_project` with only memberships.
It sets the project role of the user and the custom groups of the user.
A user has one project role in a project.
It is separate from `User`, because a user can exist before the project and be a member of many projects.
The project is an argument of the function, not a field of the dataclass.

The project role states what the person can do.
`dsp-vre` then sets the necessary rights on the server.

The names of the roles are open for a discussion with product management.

```python
class ProjectRole(Enum):
    READ = auto()
    WRITE = auto()
    ADMIN = auto()


@dataclass(frozen=True, kw_only=True)
class UserAccount:
    username: str
    email: str


@dataclass(frozen=True, kw_only=True)
class ProjectMembership:
    user: UserAccount
    role: ProjectRole
    groups: tuple[str, ...] = ()
```

The roles give these rights:

| Role    | Project data | Create resources | Data model, users, legal info, permissions | Current implementation |
|---------|--------------|------------------|--------------------------------------------|------------------------|
| `ADMIN` | `CR`         | Yes              | Yes                                        | `:admin`               |
| `WRITE` | `D`          | Yes              | No                                         | `:member`              |
| `READ`  | `V`          | No               | No                                         | -                      |

`CR` includes delete and the change of permissions. `D` includes delete, but not the change of permissions.
A user with `READ` can see private data of the project.

DSP-API has no read level.
Until it has one, `dsp-vre` creates a standardised custom group for `READ` in each project.
The fixed group makes the later change to a server level simple.
The group only works where it is part of the permission.
Thus, each default permission and each explicit permission must include it,
also the permissions that `xmlupload`, DSP-APP or the API set.

| JSON project file (`project`)     | Proposed field                       |
|-----------------------------------|--------------------------------------|
| `users[].username`, `email`       | `User`: same names                   |
| `users[].givenName`, `familyName` | `User.given_name`, `family_name`     |
| `users[].password`                | `User.password`                      |
| `users[].password: null`          | `User.password` from the environment |
| `users[].lang`                    | `User.language`                      |
| `users[].projects: [":admin"]`    | `ProjectRole.ADMIN`                  |
| `users[].projects: [":member"]`   | `ProjectRole.WRITE`                  |
| `users[].projects: ["other:..."]` | Not supported in `dsp-vre`           |
| `groups[].name`, `descriptions`   | `Group.name`, `Group.description`    |
| `users[].groups`                  | `ProjectMembership.groups`           |

## Data Model

### DataModel

`DataModel` holds the ontology of a data model, without its classes and properties.
Each class and each property names its data model, thus the classes and properties are separate from it.
An operation takes data models, classes and properties as separate sequences.
A class can be in a data model of the input or in a data model on the server.
The label is one string and the comment is optional.
The JSON project file of dsp-tools requires the comment, but the server does not.
They are not `Label` and `Comment`, because the server supports only one language for a data model.

```python
@dataclass(frozen=True, kw_only=True)
class DataModel:
    name: str
    label: str
    comment: str | None = None
```

### Resource Classes

`ResourceClass` is a class of the data model.
It is a union with one dataclass for each file type, and `PlainClass` for a class without a file.
On the server, `PlainClass` is a sub-class of `knora-api:Resource`.
A class with a file is a sub-class of a `knora-api` representation.
The user selects the dataclass. The user does not select the `knora-api` super-class.

The intent is to separate two kinds of super-classes:

- `project_super_classes`: classes of the same project. They give inheritance, which is visible in DSP.
- `external_mappings`: classes of external ontologies, for example CIDOC CRM. They give meaning only.

The order of `cardinalities` is the display order of the properties in the user interface.

Only a class with a file has `file_visibility`.
Only `ImageClass`, `VideoClass` and `AudioClass` accept `FileVisibility.LIMITED_VIEW`.

`part_of` makes the class a part of a compound object, for example a page of a book.
Only `ImageClass` has `part_of`, because DSP shows a compound object as a sequence of images.
The `target` of `part_of` is a `PlainClass`, the compound object.
DSP-API accepts any resource as a part and as a target. `dsp-vre` is stricter.

A part needs two properties: a link to the compound object (`isPartOf`) and its position in it (`seqnum`).
For each of the two, `part_of` uses either the property of `knora-api` or a custom property:

| Field of `PartOf` | Not given            | Given                                                     |
|-------------------|----------------------|-----------------------------------------------------------|
| `is_part_of`      | `knora-api:isPartOf` | A sub-property of `isPartOf`. Its object is the `target`. |
| `seqnum`          | `knora-api:seqnum`   | A sub-property of `seqnum`, for an integer.               |

A custom property has the fields of a normal property: name, label, comment, external mappings and visibility.
It has no subject class and no project super properties, because `part_of` sets both.
Give it in `part_of` only, not in `properties`.
Two parts can share one custom property: give the same object to both.
A shared `is_part_of` needs the same `target` in both parts.
`knora-api:isPartOf` accepts any resource as the target on the server. Only a custom `is_part_of` restricts it.

Note: the custom properties are required for parity with `dsp-tools`.
Its JSON project file allows the properties of `knora-api` and project sub-properties of `isPartOf` and `seqnum`.
A property of `knora-api` cannot have a label, a comment or external mappings of the project.
`dsp-vre` allows a comment and mappings on each item of the data model.
Thus, a custom sub-property is the only way to give them to `isPartOf` and `seqnum`.

`dsp-vre` adds the cardinalities of the two properties to the class.
The cardinality is always `ONE`: a part is in exactly one compound object, at exactly one position.
Thus, no class names a custom property of `part_of` in its `cardinalities`.

```python
@dataclass(frozen=True, kw_only=True)
class PlainClass:
    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC


@dataclass(frozen=True, kw_only=True)
class DocumentClass:
    # ... the fields of PlainClass
    file_visibility: FileVisibility | None = None


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    # ... the fields of PlainClass
    file_visibility: FileVisibility | None = None
    part_of: PartOf | None = None


@dataclass(frozen=True, kw_only=True)
class PartOf:
    target: ClassName
    is_part_of: IsPartOfProperty | None = None  # None: knora-api:isPartOf
    seqnum: SeqnumProperty | None = None  # None: knora-api:seqnum


type ResourceClass = (
    AudioClass | CompressedArchiveClass | DocumentClass | ImageClass | PlainClass | TextClass | VideoClass
)
```

The factories build the classes:

```python
classes.plain(biblio.cls("Book"), label=Label(en="Book"))
classes.image(biblio.cls("Page"), label=Label(en="Page"), part_of=classes.part_of(target=biblio.cls("Book")))
classes.image(
    biblio.cls("Plate"),
    label=Label(en="Plate"),
    part_of=classes.part_of(
        target=biblio.cls("Book"),
        is_part_of=properties.is_part_of(biblio.prop("isPlateOf"), label=Label(en="Plate of")),
        seqnum=properties.seqnum(
            biblio.prop("plateNumber"),
            label=Label(en="Plate number"),
            comment=Comment(en="The position of the plate in the book"),
        ),
    ),
)
classes.image(biblio.cls("Photo"), label=Label(en="Photo"), file_visibility=FileVisibility.LIMITED_VIEW)
```

| Factory                      | Dataclass                | `knora-api` super-class     |
|------------------------------|--------------------------|-----------------------------|
| `classes.audio`              | `AudioClass`             | `AudioRepresentation`       |
| `classes.compressed_archive` | `CompressedArchiveClass` | `ArchiveRepresentation`     |
| `classes.document`           | `DocumentClass`          | `DocumentRepresentation`    |
| `classes.image`              | `ImageClass`             | `StillImageRepresentation`  |
| `classes.plain`              | `PlainClass`             | `Resource`                  |
| `classes.text`               | `TextClass`              | `TextRepresentation`        |
| `classes.video`              | `VideoClass`             | `MovingImageRepresentation` |

`validate()` checks these rules:

- `LIMITED_VIEW` is only on `ImageClass`, `VideoClass` or `AudioClass`.
- A class with `visibility=PRIVATE` has no `file_visibility`. The private class already makes the file private.
- A property has a maximum of one cardinality on the class.
- The custom properties of `part_of` are valid properties.

`dsp-vre` checks these rules on the complete input:

- The target of `part_of` is a `PlainClass`.
- No class names a custom property of `part_of` in its `cardinalities`.
- A custom property of `part_of` has a unique name. Two parts can share the same property object.
- A custom `is_part_of` property has one target. Its object on the server is one class.
- Each reference resolves.
- The visibility rules in [Permissions](#permissions).

### Cardinality

`Cardinality` connects a property to a class.
`Cardinality.visibility` applies only to this property on this class, not to the property on other classes.

```python
class CardinalityNumber(Enum):
    ZERO_OR_ONE = auto()
    ONE = auto()
    ZERO_OR_MORE = auto()
    ONE_OR_MORE = auto()


@dataclass(frozen=True, kw_only=True)
class Cardinality:
    property_name: PropertyName
    cardinality: CardinalityNumber
    visibility: Visibility = Visibility.PUBLIC
```

Each factory sets the cardinality number:

```python
cardinalities.one(biblio.prop("hasTitle"))
cardinalities.zero_or_more(biblio.prop("hasNote"), visibility=Visibility.PRIVATE)
```

| Factory                      | JSON project file |
|------------------------------|-------------------|
| `cardinalities.zero_or_one`  | `0-1`             |
| `cardinalities.one`          | `1`               |
| `cardinalities.zero_or_more` | `0-n`             |
| `cardinalities.one_or_more`  | `1-n`             |

The names of the factories can change after the implementation.

### Properties

`Property` is a union with one dataclass for each value type.
The dataclass states the intent, for example a text with many lines.
`dsp-vre` then selects the correct `knora-api` super-property, value type and GUI element.

The dataclass replaces the combination of `super`, `object` and `gui_element` in the JSON project file.

As with classes, `project_super_properties` gives inheritance and `external_mappings` gives meaning only.

`LinkProperty.target_restriction` is the class that a link points to.
`None` means that the link can point to any resource.
`ControlledVocabularyProperty.controlled_vocabulary` is the controlled vocabulary of the property.

```python
@dataclass(frozen=True, kw_only=True)
class TextOneLineProperty:
    name: PropertyName
    label: Label
    comment: Comment | None = None
    subject_class: ClassName | None = None
    project_super_properties: tuple[PropertyName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    visibility: Visibility = Visibility.PUBLIC


@dataclass(frozen=True, kw_only=True)
class LinkProperty:
    # ... the fields of TextOneLineProperty
    target_restriction: ClassName | None = None


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyProperty:
    # ... the fields of TextOneLineProperty
    controlled_vocabulary: ControlledVocabularyRef


type Property = (
    BooleanProperty
    | ColorProperty
    | CommentProperty
    | ControlledVocabularyProperty
    | DateProperty
    | DecimalProperty
    | GeolocationProperty
    | GeonameProperty
    | IntegerProperty
    | LinkProperty
    | LinkToClassWithFileProperty
    | RegionPreviewProperty
    | TextFormattedProperty
    | TextMultiLineProperty
    | TextOneLineProperty
    | TimeProperty
    | UriProperty
)
```

The factories build the properties:

```python
properties.text_one_line(biblio.prop("title"), label=Label(en="Title", de="Titel"))
properties.link(biblio.prop("hasAuthor"), target_restriction=biblio.cls("Person"), label=Label(en="Author"))
properties.controlled_vocabulary(
    biblio.prop("hasGenre"),
    controlled_vocabulary=ControlledVocabularyRef(name="genres"),
    label=Label(en="Genre"),
)
```

`dsp-vre` checks these rules on the complete input:

- The `target_restriction` of `LinkToClassWithFileProperty` is a class with a file, or `None`.
- Each reference resolves.

The table shows which dataclass replaces which combination in the JSON project file.

| Factory                              | Dataclass                      | `super`             | `object`                               | `gui_element`   |
|--------------------------------------|--------------------------------|---------------------|----------------------------------------|-----------------|
| `properties.boolean`                 | `BooleanProperty`              | `hasValue`          | `BooleanValue`                         | `Checkbox`      |
| `properties.color`                   | `ColorProperty`                | `hasColor`          | `ColorValue`                           | `Colorpicker`   |
| `properties.comment`                 | `CommentProperty`              | `hasComment`        | `TextValue`                            | `Richtext`      |
| `properties.controlled_vocabulary`   | `ControlledVocabularyProperty` | `hasValue`          | `ListValue`                            | `List`          |
| `properties.date`                    | `DateProperty`                 | `hasValue`          | `DateValue`                            | `Date`          |
| `properties.decimal`                 | `DecimalProperty`              | `hasValue`          | `DecimalValue`                         | `Spinbox`       |
| `properties.geolocation`             | `GeolocationProperty`          | `hasValue`          | `GeolocationValue`                     | `Geolocation`   |
| `properties.geoname`                 | `GeonameProperty`              | `hasValue`          | `GeonameValue`                         | `Geonames`      |
| `properties.integer`                 | `IntegerProperty`              | `hasValue`          | `IntValue`                             | `Spinbox`       |
| `properties.link`                    | `LinkProperty`                 | `hasLinkTo`         | a class, or `Resource`                 | `Searchbox`     |
| `properties.link_to_class_with_file` | `LinkToClassWithFileProperty`  | `hasRepresentation` | a class with file, or `Representation` | `Searchbox`     |
| `properties.region_preview`          | `RegionPreviewProperty`        | `hasRegionPreview`  | `RegionPreviewValue`                   | `RegionPreview` |
| `properties.text_formatted`          | `TextFormattedProperty`        | `hasValue`          | `TextValue`                            | `Richtext`      |
| `properties.text_multi_line`         | `TextMultiLineProperty`        | `hasValue`          | `TextValue`                            | `Textarea`      |
| `properties.text_one_line`           | `TextOneLineProperty`          | `hasValue`          | `TextValue`                            | `SimpleText`    |
| `properties.time`                    | `TimeProperty`                 | `hasValue`          | `TimeValue`                            | `TimeStamp`     |
| `properties.uri`                     | `UriProperty`                  | `hasValue`          | `UriValue`                             | `SimpleText`    |
| `properties.is_part_of`              | `IsPartOfProperty`             | `isPartOf`          | the `target` of `PartOf`               | `Searchbox`     |
| `properties.seqnum`                  | `SeqnumProperty`               | `seqnum`            | `IntValue`                             | `Spinbox`       |

`DecimalProperty` and `IntegerProperty` always use `Spinbox`, as in DSP-APP.
`IsPartOfProperty` and `SeqnumProperty` are not part of `Property`: they are only in `PartOf`.
The JSON project file also allows `SimpleText`. This is a breaking change.

| JSON project file                                               | Proposed field                                       |
|-----------------------------------------------------------------|------------------------------------------------------|
| `ontologies[].name`, `label`, `comment`                         | `DataModel`: same names                              |
| `ontologies[].resources`, `properties`                          | `classes`, `properties` of the operation             |
| `resources[].labels`, `comments`                                | `label`, `comment` of the class                      |
| `resources[].super` (project class)                             | `project_super_classes` of the class                 |
| `resources[].super` (external class)                            | `external_mappings` of the class                     |
| `resources[].super: Resource`                                   | `classes.plain`                                      |
| `resources[].super: StillImageRepresentation` (and other files) | `classes.image` (and other file factories)           |
| `cardinalities[].propname`, `cardinality`                       | `cardinalities.<factory>(PropertyName)`              |
| `cardinalities[].gui_order`                                     | Order of `cardinalities` of the class                |
| `properties[].super: isPartOf`, `seqnum`                        | `ImageClass.part_of`                                 |
| `properties[].labels`, `comments`                               | `label`, `comment` of the property                   |
| `properties[].super` (project property)                         | `project_super_properties` of the property           |
| `properties[].super` (external property)                        | `external_mappings` of the property                  |
| `properties[].subject`                                          | `subject_class` of the property                      |
| `properties[].super`, `object`, `gui_element`                   | `properties.<factory>`                               |
| `properties[].object` (class name)                              | `target_restriction` of the link property            |
| `properties[].object: Resource`, `Representation`               | `target_restriction = None`                          |
| `properties[].gui_attributes: {"hlist": ...}`                   | `ControlledVocabularyProperty.controlled_vocabulary` |

### Permissions

A permission hides data from users outside the project.
The default is public. Thus, the user sets a visibility only on the items that need one.

```python
class Visibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()


class FileVisibility(Enum):
    PUBLIC = auto()
    PRIVATE = auto()
    LIMITED_VIEW = auto()
```

The levels give these rights:

| Level        | `ADMIN` | `WRITE` | `READ` | Known and unknown users |
|--------------|---------|---------|--------|-------------------------|
| Public       | `CR`    | `D`     | `V`    | `V`                     |
| Private      | `CR`    | `D`     | `V`    | None                    |
| Limited view | `CR`    | `D`     | `V`    | `RV`                    |

A visibility applies to one of these targets:

| Target                    | Field                                  |
|---------------------------|----------------------------------------|
| All data of the project   | `ProjectPermissionSettings.visibility` |
| A class and its file      | `visibility` of the class              |
| The file of a class       | `file_visibility` of the class         |
| A property on all classes | `visibility` of the property           |
| A property on one class   | `Cardinality.visibility`               |

The default value is always valid.
With the default, the effective level is the most restricted level of the item and its parents.
For example, a public property on a private class is private.
`Visibility.PUBLIC` is the default, thus an explicit `PUBLIC` has the same effect.

An explicit value that is less restricted than its parent is a problem.
`validate()` of a class checks that a private class has no `file_visibility`.
`dsp-vre` checks this rule on the complete input:

- If `ProjectPermissionSettings.visibility` is `PRIVATE`, no class has `file_visibility` `PUBLIC` or `LIMITED_VIEW`.

On the server, a visibility is a default object access permission (DOAP).
The server applies a DOAP only to data that it creates after the DOAP.
Thus, a visibility is the default for new data. It does not change data that exists.

A file is a value of the resource, and Sipi uses only the permissions of the file value.
Thus, for a private class, `dsp-vre` also creates a DOAP for the file value.
The user does not see this DOAP.

| JSON project file (`project`)                      | Proposed field                                                               |
|----------------------------------------------------|------------------------------------------------------------------------------|
| `default_permissions: "public"`                    | `ProjectPermissionSettings.visibility = PUBLIC` (default)                    |
| `default_permissions: "private"`                   | `ProjectPermissionSettings.visibility = PRIVATE`                             |
| `default_permissions_overrule.private` (class)     | `visibility = PRIVATE` of the class                                          |
| `default_permissions_overrule.private` (property)  | `visibility = PRIVATE` of the property                                       |
| `default_permissions_overrule.limited_view: [...]` | `file_visibility = LIMITED_VIEW` of the class                                |
| `default_permissions_overrule.limited_view: "all"` | `dsp-tools` sets it on each image, video and audio class of a public project |
| Not available                                      | `Cardinality.visibility`                                                     |
| Not available                                      | `FileVisibility.PRIVATE`                                                     |

## Controlled Vocabularies

`ControlledVocabulary` is a tree of nodes. The JSON project file calls it a list.
`ControlledVocabularyNode` can have sub-nodes, thus the tree can have many levels.

```python
@dataclass(frozen=True, kw_only=True)
class ControlledVocabulary:
    name: str
    label: Label
    comment: Comment
    nodes: tuple[ControlledVocabularyNode, ...]


@dataclass(frozen=True, kw_only=True)
class ControlledVocabularyNode:
    name: str
    label: Label
    comment: Comment | None = None
    nodes: tuple[ControlledVocabularyNode, ...] = ()
```

| JSON project file (`lists`)  | Proposed field                              |
|------------------------------|---------------------------------------------|
| `lists[].name`               | `ControlledVocabulary.name`                 |
| `lists[].labels`, `comments` | `ControlledVocabulary.label`, `comment`     |
| `lists[].nodes`              | `ControlledVocabulary.nodes`                |
| `nodes[].name`               | `ControlledVocabularyNode.name`             |
| `nodes[].labels`, `comments` | `ControlledVocabularyNode.label`, `comment` |
| `nodes[].nodes`              | `ControlledVocabularyNode.nodes`            |

The `nodes` argument of `node()` builds the sub-nodes. The example has three levels:

```python
colours = controlled_vocabularies.controlled_vocabulary(
    name="colours",
    label=Label(en="Colours"),
    comment=Comment(en="Colours of the objects"),
    nodes=(
        controlled_vocabularies.node(
            name="warm",
            label=Label(en="Warm colours"),
            nodes=(
                controlled_vocabularies.node(
                    name="red",
                    label=Label(en="Red"),
                    nodes=(
                        controlled_vocabularies.node(name="crimson", label=Label(en="Crimson")),
                        controlled_vocabularies.node(name="scarlet", label=Label(en="Scarlet")),
                    ),
                ),
                controlled_vocabularies.node(name="orange", label=Label(en="Orange")),
            ),
        ),
        controlled_vocabularies.node(name="cold", label=Label(en="Cold colours")),
    ),
)
```

`validate()` of a vocabulary includes the problems of all nodes in the tree.
It reports one `DuplicateName` for each node name that occurs more than once in the tree.
A node name must also be unique in the project. The check on the complete input checks this rule.

DSP-API requires comments on a controlled vocabulary, but not on a node.
The JSON project file makes `lists[].comments` optional. Thus, `dsp-tools` must supply comments if the file has none.

## Open Questions

The stubs in `src/dsp_vre/` show these problems in the interaction of the parts:

1. Only `set_up_project` has `dry_run`. `add_data_model` also checks against the server. Does it need `dry_run`?
2. `connect()` returns `Connected | Failure`, and `allowed_operations()` returns `frozenset[Operation] | Failure`.
   They are not a `Result`. Thus, the user handles two result shapes.
3. A successful dry run and a real run that creates nothing both return `Success()`. Do we need a separate variant?
4. The factory `classes.image` has 9 parameters.
   `set_up_project` and `add_to_project` have 13.
   The ruff limit is 8, thus they need a `noqa`.
5. Two ways build a name: `names.class_name(...)` and `names("biblio").cls(...)`.

## Not Supported

`dsp-vre` does not support these parts of the JSON project file.
They are the exceptions to the parity rule in the ADR.

| JSON project file                                                       | Reason                                                                     |
|-------------------------------------------------------------------------|----------------------------------------------------------------------------|
| `prefixes`                                                              | Replaced by the [Names and References](#names-and-references) rule.        |
| `gui_attributes` other than `hlist`                                     | `dsp-tools create` ignores them today.                                     |
| `gui_element`: `Radio`, `Pulldown`                                      | `dsp-tools create` does not support them today.                            |
| `gui_element: SimpleText` for `IntValue`, `DecimalValue`                | `DecimalProperty` and `IntegerProperty` always use `Spinbox`.              |
| `resources[].super`: `Representation`, `DDDRepresentation`, `Region`    | Out of scope for the first release. No file ingest for 3D.                 |
| `isPartOf`, `seqnum` other than on an image class, with cardinality `1` | DSP shows a compound object as a sequence of images. See `part_of`.        |
| `isPartOf` with a target that has a file                                | The target of a compound object is a `PlainClass`.                         |
| `users[].projects` of other projects                                    | `dsp-tools create` ignores them today. The project is a function argument. |

## Not Supported Yet

The interface has these features, but `dsp-vre` cannot write them yet, because `dsp-tools create` does not have them.
An input with one of them gives a `Failure` with `NotSupportedYet`, and nothing is written.

| Feature                                     | Context of the problem      |
|---------------------------------------------|-----------------------------|
| `ProjectRole.READ`                          | `MembershipContext`         |
| `ProjectPermissionSettings.restricted_view` | `PermissionSettingsContext` |
| `Cardinality.visibility=PRIVATE`            | The name of the class       |
| `file_visibility=FileVisibility.PRIVATE`    | The name of the class       |

## Example: Set Up a Project

The example sets up a public project with 2 classes, 3 properties and 5 cardinalities.
Outside users see the images of `Page` only at a lower resolution.

```python
biblio = names("biblio")  # binds the data model name, for short names in references

# Data model
data_model = DataModel(name="biblio", label="Bibliography")

# Properties
title = properties.text_one_line(biblio.prop("title"), label=Label(en="Title"))
publication_date = properties.date(biblio.prop("publicationDate"), label=Label(en="Publication date"))
note = properties.text_multi_line(biblio.prop("note"), label=Label(en="Note"))

# Classes
book = classes.plain(
    biblio.cls("Book"),
    label=Label(en="Book"),
    cardinalities=(  # the order is the display order in the user interface
        cardinalities.one(biblio.prop("title")),
        cardinalities.zero_or_one(biblio.prop("publicationDate")),
        cardinalities.zero_or_more(biblio.prop("note")),
    ),
)
page = classes.image(
    biblio.cls("Page"),
    label=Label(en="Page"),
    cardinalities=(
        cardinalities.zero_or_one(biblio.prop("title")),
        cardinalities.zero_or_more(biblio.prop("note")),
    ),
    part_of=classes.part_of(target=biblio.cls("Book")),  # a page of a book: knora-api:isPartOf and knora-api:seqnum
    file_visibility=FileVisibility.LIMITED_VIEW,  # outside users see a restricted view of the image
)

# Project and its permissions
project = projects.project(
    shortcode="0854", shortname="daschland", longname="Daschland", description=Description(en="A project")
)
# the project is public by default. The restricted view shows images at 10% of their size
permission_settings = project_permissions.settings(restricted_view=restricted_view.percent(percent=10))

# Set up everything in one call
result = set_up_project(
    session,
    project=project,
    permission_settings=permission_settings,
    data_models=(data_model,),
    classes=(book, page),
    properties=(title, publication_date, note),
)
```

The example shows the target interface. Until `dsp-vre` writes `restricted_view`,
the result is a `Failure` with a `NotSupportedYet` problem (see [Not Supported Yet](#not-supported-yet)).

## Example: Validate a Plain Class

The example shows the three steps of the [Validation](#validation) for a `PlainClass`.

Note: the check on the complete input validates all items of the input together.
For this check, `dsp-vre` first gets the items of the project from the server into `ExistingItems`.
Thus, a reference to an item that is already on the server also resolves.

`PlainClass` has no permission rule of its own: the type has no `file_visibility`, and `PUBLIC` is the default.

```python
# classes.py: the factory builds the name, accepts any sequence and stores a tuple
def plain(*, data_model: str, name: str, label: Label, cardinalities: Sequence[Cardinality] = ()) -> PlainClass:
    class_name = ClassName(data_model=data_model, name=name)
    return PlainClass(name=class_name, label=label, cardinalities=to_tuple(cardinalities, "cardinalities"))


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    name: ClassName
    label: Label
    cardinalities: tuple[Cardinality, ...] = ()

    def __post_init__(self) -> None:
        # a wrong Python type is a bug of the caller: raise at once, with all wrong fields in one TypeError
        errors = [
            type_error(self.name, ClassName, "name"),
            type_error(self.label, Label, "label"),
            tuple_type_error(self.cardinalities, Cardinality, "cardinalities"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        # the types are correct here. The name holds the data model, thus the context is complete
        context = self.as_context()
        duplicate_problems = _duplicate_cardinalities(self.cardinalities, context)
        return self.name.validate(context) + self.label.validate(context) + duplicate_problems


def _duplicate_cardinalities(cards: tuple[Cardinality, ...], context: ClassName) -> tuple[ProblemDetails, ...]:
    props = [c.property_name for c in cards]
    duplicates = sorted({p for p in props if props.count(p) > 1}, key=lambda p: (p.data_model, p.name))
    # the context is the class, the detail names the property
    return tuple(ProblemDetails(detail=DuplicateCardinality(property_name=p), context=context) for p in duplicates)


# A wrong type raises when the object is built
classes.plain("Book", label=Label(en="Book"))
# TypeError: PlainClass has fields with a wrong type:
# - name expects ClassName, got 'Book'

# All domain problems are a flat tuple, one ProblemDetails for each issue
book = classes.plain(biblio.cls("Book"), label=Label(), cardinalities=(cardinalities.one(biblio.prop("author")),))
# The check of the complete input: each property of a cardinality resolves
project_input = ProjectInput(shortcode="0854", data_models=(data_model,), classes=(book,), properties=(title,))
problems = book.validate() + check_complete_input(project_input, existing=ExistingItems())
for problem in sort_problems(problems):
    print(problem.to_string())
# biblio:Book: The label has no language.
# biblio:Book: The reference to 'biblio:author' does not resolve.
```
