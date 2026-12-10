# The Create Pipeline

`set_up_project` and `add_to_project` (`set_up.py`) run the pipeline in `_create/`.
The pipeline converts the public dataclasses into the models of the server code, and the outcome of the server code
into the public `Result`.

`_create/` is private: only `set_up.py` and `permissions/users.py` import it.
The server code in `_create/server/` and `_create/serialisation/` is a copy of the code of `dsp-tools create`.
It does not know the public dataclasses. `_create/to_parsed.py` and `_create/to_result.py` connect the two sides.
The boundaries are in `ARCH-MAP.md` at the root of the repository.

The design records are in the `docs/` folder of this package on GitHub:
`adr/0001-public-interface.md`, `create-interface.md` and `create-usage.md`.

## Overview

```mermaid
---
title: One run of set_up_project or add_to_project
---
stateDiagram-v2
    state "set_up_project<br/>add_to_project" as entry
    state "RunInput" as runinput
    state "read_project_on_server" as read
    state "validation_problems" as validate
    state "Failure" as failure
    state "empty Success" as dry
    state "_write" as write
    state "_project_items" as items
    state "to_result" as toresult
    state "Success or PartialSuccess" as result
    [*] --> entry
    entry --> runinput: public dataclasses
    runinput --> read
    read --> failure: error of the server
    read --> validate: ProjectOnServer
    validate --> failure: problems
    validate --> dry: dry_run
    validate --> write: no problems
    write --> failure: project step fails
    write --> items: WriteContext
    items --> toresult: one StepResult for each step
    toresult --> result
```

- `RunInput` (`_create/validation.py`) holds the `Project` (`None` for `add_to_project`), the legal settings and a
  `ProjectInput` with all other items.
- `ProjectOnServer` (`_create/models/server_project_info.py`) holds the project IRI, the `ExistingItems` and the
  members of the project.
  The validation uses it to resolve references, and the writes use it to skip the items that exist.
- `validation_problems` joins the existence check, `validate()` of each item, `check_complete_input` and
  `unsupported_problems`.
- `WriteContext` (`_create/writes.py`) holds what each step needs: the session, the project IRI, the input,
  the existing items, `ProjectIris` and the receiver of the progress events.

## From the Public Dataclasses to the API

Each step of `_project_items` converts the public dataclasses with a function of `to_parsed`,
then gives the `Parsed*` models to the server code.
The server code serialises them and sends them to the API.
Users and memberships have no `Parsed*` model: `_create/users.py` builds the requests directly.

<!-- markdownlint-disable MD013 -->
```mermaid
---
title: Conversions of each step
---
stateDiagram-v2
    state "Project" as project {
        state "Project<br/>ProjectLegalSettings" as p_pub
        state "ParsedProjectMetadata" as p_parsed
        state "dict" as p_req
        state "project IRI" as p_out
        p_pub --> p_parsed: project_metadata
        p_parsed --> p_req: serialise_project
        p_req --> p_out: create_project
    }
    state "Controlled vocabularies" as cv {
        state "ControlledVocabulary" as cv_pub
        state "ParsedList" as cv_parsed
        state "dict for each list and node" as cv_req
        state "ListNameToIriLookup" as cv_out
        cv_pub --> cv_parsed: lists
        cv_parsed --> cv_req: _serialise_list<br/>_serialise_node
        cv_req --> cv_out: create_lists
    }
    state "Groups" as grp {
        state "Group" as g_pub
        state "ParsedGroup" as g_parsed
        state "dict" as g_req
        state "GroupNameToIriLookup" as g_out
        g_pub --> g_parsed: groups
        g_parsed --> g_req: serialise_one_group
        g_req --> g_out: create_groups
    }
    state "Users" as usr {
        state "User" as u_pub
        state "dict" as u_req
        state "user IRI" as u_out
        u_pub --> u_req: _user_dict
        u_req --> u_out: write_users
    }
    state "Memberships" as mem {
        state "ProjectMembership" as m_pub
        state "MembershipTargets" as m_targets
        state "API calls" as m_req
        m_pub --> m_targets: user IRIs<br/>GroupNameToIriLookup
        m_targets --> m_req: write_memberships
    }
    state "Data models" as dm {
        state "DataModel" as d_pub
        state "ParsedOntology" as d_parsed
        state "JSON-LD" as d_req
        state "ProjectIriLookup" as d_out
        d_pub --> d_parsed: ontologies
        d_parsed --> d_req: serialise_ontology_graph_for_request
        d_req --> d_out: create_new_ontologies
    }
    state "Classes" as cls {
        state "ResourceClass" as c_pub
        state "ParsedClass" as c_parsed
        state "rdflib Graph" as c_graph
        state "JSON-LD" as c_req
        state "CreatedIriCollection" as c_out
        c_pub --> c_parsed: parsed_class
        c_parsed --> c_graph
        c_graph --> c_req: serialise_class_graph_for_request
        c_req --> c_out: create_all_classes
    }
    state "Properties" as prop {
        state "Property<br/>part_of of ImageClass" as pr_pub
        state "ParsedProperty" as pr_parsed
        state "rdflib Graph" as pr_graph
        state "JSON-LD" as pr_req
        state "CreatedIriCollection" as pr_out
        pr_pub --> pr_parsed: parsed_property<br/>part_of_properties
        pr_parsed --> pr_graph: list IRI from ListNameToIriLookup
        pr_graph --> pr_req: serialise_property_graph_for_request
        pr_req --> pr_out: create_all_properties
    }
    state "Cardinalities" as card {
        state "ResourceClass.cardinalities<br/>ResourceClass.part_of" as ca_pub
        state "ParsedOntology with<br/>ParsedClassCardinalities" as ca_parsed
        state "rdflib Graph" as ca_graph
        state "JSON-LD" as ca_req
        ca_pub --> ca_parsed: cardinalities_by_data_model
        ca_parsed --> ca_graph
        ca_graph --> ca_req: serialise_cardinality_graph_for_request
        ca_req --> [*]: add_all_cardinalities
    }
    state "Permissions" as perm {
        state "ProjectPermissionSettings<br/>written classes and properties" as pe_pub
        state "ParsedPermissions" as pe_parsed
        state "dict for each DOAP" as pe_req
        pe_pub --> pe_parsed: permissions
        pe_parsed --> pe_req: create_default_permissions<br/>create_overrules
    }
    [*] --> project
    project --> cv
    cv --> grp
    grp --> usr
    usr --> mem
    mem --> dm
    dm --> cls
    cls --> prop
    prop --> card
    card --> perm
```
<!-- markdownlint-enable MD013 -->

- `add_to_project` skips the project step. It reads the project IRI from `ProjectOnServer`.
- The class, property and cardinality steps use `_new_items`: they write only the items of a data model that the
  server accepted, and that are not on the server.
- A new project gets `create_default_permissions`. `add_to_project` calls `create_overrules` for the new private
  items only.

### Main Transformations of `to_parsed`

| Public value                                      | Server value                                                                                            |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `ClassName`, `PropertyName`                       | `http://<server>/ontology/<shortcode>/<data_model>/v2#<name>` (`ProjectIris.name`)                      |
| `DataModel.name`                                  | The same IRI without `#<name>` (`ProjectIris.data_model`)                                               |
| `Labels`, `Comments`, `Descriptions`              | `{lang: text}` without the empty languages (`_texts`). Empty comments are `None`.                       |
| `License`                                         | `http://rdfh.ch/licenses/<slug>` (`license_iri`)                                                        |
| Factory of the class, for example `classes.image` | Super-class of `knora-api`, for example `StillImageRepresentation`. `project_super_classes` replace it. |
| Factory of the property                           | Super-property, object type and GUI element (`_VALUE_PROPERTIES`, `_knora_super_object_and_gui`)        |
| `ControlledVocabularyRef`                         | `node_name` of the `ParsedProperty`. `create_all_properties` resolves it with `ListNameToIriLookup`.    |
| `CardinalityNumber`                               | `Cardinality` (`C_0_1`, `C_1`, `C_0_N`, `C_1_N`). The position in the list is the `gui_order`.          |
| `part_of` of an image class                       | Cardinalities `C_1` of `isPartOf` and `seqnum`, after the other cardinalities                           |
| `Visibility`, `FileVisibility`                    | `ParsedPermissions`: default permissions, overrules of private items, limited view, private file values |

## From the Outcome of the Server Code to the Result

The server code reports problems in three ways: exceptions of the clients, `CollectedProblems`, and a `bool`.
Each step converts them into `ProblemDetails` in a `StepResult`.

```mermaid
---
title: Problems to Result
---
stateDiagram-v2
    state "validation_problems" as validation
    state "exception in SERVER_ERRORS" as exception
    state "server_problem" as server_problem
    state "ServerUnreachable or RejectedByServer<br/>with ServerContext" as server_detail
    state "UnableToCreateProjectError<br/>ProjectExists" as project_failed
    state "CollectedProblems" as collected
    state "rejections" as rejections
    state "RejectedByServer<br/>with the context of the item" as item_detail
    state "False" as false
    state "rejection" as rejection
    state "StepResult.failed" as failed
    state "to_result" as to_result
    state "Failure" as failure
    state "PartialSuccess" as partial
    validation --> failure: problems
    exception --> server_problem
    server_problem --> server_detail
    server_detail --> failure: before the first write
    server_detail --> failed: during the writes<br/>stops the run
    project_failed --> failure
    collected --> rejections: listed
    rejections --> item_detail
    item_detail --> failed
    false --> rejection
    rejection --> failed
    failed --> to_result
    to_result --> partial
```

- `rejections` maps the object that the server code names (an IRI, a name, or `"class / property"` for a
  cardinality) to the public `Context`. A problem of an unknown object gets `context=None`, and its reason names the
  object.
- The data model step pairs each rejected data model with a problem by their order (`writes.data_models`).
  The server code does not name the data model in the problem.
- `to_result` gives `PartialSuccess` if a step has a failed item. Otherwise it gives `Success`.
  Only the validation, the read before the writes and the project step give a `Failure`.

## Progress Events

Each step makes a `StepTracker` (`_create/progress.py`) with the number of its items.
The step gives `tracker.item_done` to the server code as the `on_item_done` callback.
An item that exists or that the step skips counts as done at once.

```mermaid
---
title: Events of one step
---
stateDiagram-v2
    state "StepTracker(step, total)" as tracker
    state "no events" as none
    [*] --> tracker
    tracker --> none: start, total is 0
    tracker --> StepStarted: start, total is above 0
    StepStarted --> ItemDone: item_done
    ItemDone --> ItemDone: item_done, done is below total
    ItemDone --> StepFinished: done is total
    StepFinished --> [*]
```

The steps send their events in the order of `ProgressStep`:
`VALIDATION`, `PROJECT`, `CONTROLLED_VOCABULARIES`, `GROUPS`, `USERS`, `MEMBERSHIPS`, `DATA_MODELS`, `CLASSES`,
`PROPERTIES`, `CARDINALITIES`, `PERMISSIONS`.
`VALIDATION` and `PROJECT` have one item.
`PERMISSIONS` has one item, or none if `add_to_project` has no settings and no overrules.
`add_to_project` sends `PROJECT` only if the input has legal settings, which it reports as skipped.
