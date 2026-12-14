# DaSCH Service Platform tools

This file is an index, not a glossary — do not add vocabulary here.
Each package of the uv workspace is one bounded context with its own `CONTEXT.md`.

## Bounded contexts

- [dsp-tools](packages/dsp-tools/CONTEXT.md): the CLI and the `xmllib` library.
  Its terms follow the JSON project file and the XML data file (ontology, list, resource instance).
- [dsp-vre](packages/dsp-vre/CONTEXT.md): the Python client library for the DSP-API.
  Its terms are for researchers and hide the terms of the DSP-API (data model, controlled vocabulary, visibility).

## Relationships

- dsp-tools depends on dsp-vre. dsp-vre never imports dsp-tools.
- One concept can have a different name in each context. For example, one ontology is an **Ontology** in
  dsp-tools and a **Data model** in dsp-vre. Use the term of the context that owns the code.
