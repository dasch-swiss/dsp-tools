# dsp-vre

The Python client library for the DSP-API of a DSP server, for DaSCH tools, DaSCH services and researchers.
Its terms hide the terms of the DSP-API: the user never sees routes, JSON-LD or IRIs in the input.

## Language

### Project and data model

**Project**:
The container on the server that holds all other items of one research project.

**Data model**:
One set of classes and properties of a project, with a name that is unique in the project.
_Avoid_: ontology

**Class**:
A kind of item in a data model, with its cardinalities and the type of file that its resources have.
_Avoid_: resource class

**Property**:
A field of a data model, with the type of its values.

**Cardinality**:
The number of values of one property that a resource of one class has: `zero_or_one`, `one`, `zero_or_more`
or `one_or_more`.

**Controlled vocabulary**:
A tree of nodes that the values of a property must come from.
_Avoid_: list, hierarchical list

**Node**:
One entry of a controlled vocabulary, with a name that no other node and no controlled vocabulary of the project has.
_Avoid_: list node

### Permissions

**User account**:
An account on the server, found by its username and its email. It does not belong to a project.
_Avoid_: user (alone, when the account and the membership differ)

**Custom group**:
A group of users that belongs to one project.
_Avoid_: group (alone, when the built-in groups of the server are also meant)

**Membership**:
The link between a user account and a project, with a project role and optional custom groups.

**Project role**:
The level of work that a member can do in a project: `READ`, `WRITE` or `ADMIN`.
_Avoid_: permission, permission level

**Visibility**:
Who can see a project, a class, a property or a file: `PUBLIC` or `PRIVATE`, and for a file also
`LIMITED_VIEW`.
_Avoid_: permission, default permission, DOAP

**Admin visibility**:
The separate visibility of the data that a project admin or a system admin creates. It goes before each other visibility.

**Restricted view**:
How a file with `LIMITED_VIEW` looks for a user who is not a member: smaller, or with a watermark.

### Operations and results

**Session**:
The logged-in connection to one server, which each operation takes as its first argument.

**Operation**:
A public function that writes or reads items on the server, for example `create_or_skip_groups`.

**Factory**:
A public function that builds one input dataclass, for example `vre_permissions.group`.

**Name**:
The identifier that the user gives an item, which other items use to refer to it.
_Avoid_: ID, IRI

**Result**:
The return value of an operation: a `Success` with a value, or a `Failure` with a problem.

**Problem**:
A failure that is part of the meaning of an operation, for example a project that does not exist.
A context says where the problem is.
_Avoid_: error (for a runtime condition)

**Input problem**:
One issue of the input, found before the first write. `InvalidInput` holds all of them.
_Avoid_: validation error

**Defect**:
The reason why an operation cannot give an answer, for example a lost connection.
_Avoid_: failure (a `Failure` can also hold a problem)

**Primitive**:
An internal function that takes one item, does one write to the server and returns one result.

**Step**:
One planned write in the run of an operation, with one primitive. If a read found the item, it writes nothing.

**Report**:
What an operation wrote: one entry for each step, with the item of the input and the outcome.

**Preview**:
What an operation would do with a valid input: which writes are missing, which items exist, and the known problems.
_Avoid_: report (it tells what an operation wrote), dry run

**Known value**:
A value of the server that a step keeps for a later step, for example the version of a data model.
_Avoid_: token (only the login has a token)

**Strict, skip and verified variant**:
The three ways to treat an item that exists. `create_users` is strict: the item is a problem.
`create_or_skip_users` skips it and does not compare it. `create_or_ensure_users` verifies that it matches the input.

## Relationships

- A **Project** has one or more **Data models**, and optionally **Controlled vocabularies**, **Custom groups**
  and **Memberships**.
- A **Data model** has **Classes** and **Properties**. A **Class** has **Cardinalities**, each on one
  **Property**.
- A **Membership** joins one **User account** to one **Project**, with one **Project role**.
- An **Operation** takes a **Session** and returns a **Result**.
- A **Report** has one entry for each **Step**. An item of the input can have several **Steps**.
- A **Defect** ends the run. A **Problem** of a **Step** blocks only the **Steps** that need it.

## Example dialogue

> **Dev:** "The user gives a **Membership** for an account that is on the server. Do we update its
> **Project role**?"
> **Reviewer:** "No. `add_or_skip_memberships` adds the missing parts, and its **Report** shows the others as `Existing`.
> It removes no role. An update is a separate **Operation**."

## Flagged ambiguities

- "Data model" means one ontology here, but the dsp-tools glossary uses "ontology" for that and "data model"
  only for the full set — resolved: each context keeps its own term (root `CONTEXT.md`, Relationships).
- "Permission" names both the **Project role** and the **Visibility** in DSP-API — resolved: use
  **Project role** for who can work and **Visibility** for who can see. "Permissions" names only the domain
  `permissions` and the permission settings of a project (`ProjectPermissionSettings`), never one of the two.
