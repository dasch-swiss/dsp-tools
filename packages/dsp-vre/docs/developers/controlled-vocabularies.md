# Controlled Vocabularies

```mermaid
---
title: Controlled vocabularies
---
stateDiagram-v2
    state "ControlledVocabulary" as cv_pub
    state "ParsedList" as cv_parsed
    state "dict for each list and node" as cv_req
    state "ListNameToIriLookup" as cv_out
    cv_pub --> cv_parsed: lists
    cv_parsed --> cv_req: _serialise_list<br/>_serialise_node
    cv_req --> cv_out: create_lists
```

`create_lists` skips the controlled vocabularies that are on the server.
The property step uses `ListNameToIriLookup`. See [Data model](data-model.md#properties).
