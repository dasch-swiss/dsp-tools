# Utils Module - Quick Reference

This directory contains reusable utility functions organized by use case.
All utilities rely on stateless functions, and the classes contain as less behavior as possible.

Whenever a functionality with a specific input/output (or with a specific interaction with outside services)
is shared by different commands,
it is a candidate to be included in these utilities.

**Caveat**: If the shared functionality is the HTTP interaction with a specific API route,
then it belongs to `dsp_vre/clients/` (package `dsp-vre`) rather than into these utilities.

## API Communication & Request Handling

The HTTP request helpers (retry decisions, request and response logging) are in `dsp_vre/clients/request_utils.py`
of the package `dsp-vre`. They are not in these utilities.

## User Interaction

**`interactive.py`**

- Detect whether stdin is an interactive terminal (`stdin_is_interactive`)
- Prompt helpers that stay safe on a non-interactive stdin (CI, cron, nohup, Docker without a TTY):
  `prompt_until_valid_answer` (y/n-style, returns a caller-chosen default + prints a notice) and
  `prompt_for_required_value` (free-text, raises `NonInteractiveContextCliError` naming the CLI flag)
- Which to use: `prompt_until_valid_answer` when the prompt only asks permission to proceed (the command
  can run without an answer, so a non-interactive run defaults + continues); `prompt_for_required_value`
  when the prompt gathers a value the command cannot run without (a non-interactive run must fail).
- Used by: any command that prompts the user (create, xmlupload, ingest-xmlupload, resume-xmlupload,
  start-stack, mapping/migration config, version check)

## Data Format Validation & Parsing

**`data_formats/date_util.py`**

- Parse and validate DSP date strings (calendar:era:yyyy-mm-dd:era:yyyy-mm-dd)
- Used in: XML upload workflows, date value validation

**`data_formats/iri_util.py`**

- Validate IRIs
- Convert between absolute IRIs and prefixed IRIs
- Check if IRI belongs to a DSP project
- Generate DSP ontology prefixes
- Used in: All resource and ontology operations

**`data_formats/uri_util.py`**

- Validate generic URIs
- Validate IIIF URIs (for image resources)
- Check if server is production-like
- Used in: XML upload for multimedia resources, server configuration

**`data_formats/geolocation_util.py`**

- `get_geolocation_problem`: check a geolocation (CRS code, named ordinates and an optional elevation)
  against the CRS table and the elevation range, and describe the first problem. Used in: xmllib, xmlupload.
  validate-data checks with the SHACL shapes in `api-shapes.ttl` instead.
- `DECIMAL_ORDINATE_PATTERN`: the decimal form an ordinate and the `elevation` attribute must have.
  Used in: `get_geolocation_problem`, xmllib converters.
- `compose_geolocation_literal`: the CRS-prefixed WKT literal (`POINT Z` with an optional elevation)
  that is sent to dsp-api. Used in: xmlupload only.
  xmllib writes the CRS and the ordinates as XML attributes, not the literal.

**`data_formats/shared.py`**

- Simplify names for use as node names (normalize unicode, handle special chars)
- Check if values are usable for data archiving (not NA/None/empty)
- Used in: Excel to JSON/XML conversions, data cleaning

## XML Processing

**`xml_parsing/parse_clean_validate_xml.py`**

- Parse XML files with error handling
- Remove comments and processing instructions
- Validate against XSD schema
- Transform to localnames
- Acts as an anti-corruption layer for the input XML
- Used in: All XML-based commands (xmlupload, validate-data, id2iri)

**`xml_parsing/get_parsed_resources.py`**

- Transform validated XML etree into `ParsedResource` models
- Convert local names to absolute IRIs using ontology mapping
- Parse different resource types (resource, region, link, audio/video segments)
- Extract resource values, file metadata, and migration metadata
- Core transformation in XML processing pipeline: validated XML → Python models
- Used in: XML upload and validation workflows

**`xml_parsing/get_lookups.py`**

- Extract authorship information from XML
- Extract permissions definitions from XML
- Used in: XML upload workflows for resource metadata

**`xml_parsing/models/parsed_resource.py`**

- Data models for parsed XML resources and values
- Type definitions for Knora value types
- Pyton abstraction of the data XML forms the base for work with the XML
- Used in: XML processing pipeline

**`xsd_validation_error_msg.py`**

- Format XSD validation error messages
- Bundle line number, element, attribute, and message
- Used in: XML validation error reporting

**`replace_id_with_iri.py`**

- Replace internal XML IDs with IRIs using id2iri mapping
- Handle link values and richtext references
- Detect duplicate IDs between mapping and new data
- Used in: id2iri command for incremental uploads

## JSON Processing

**`json_parsing.py`**

- Parse JSON files with comprehensive error handling
- Raise user-friendly errors for malformed JSON
- Acts as an anti-corruption layer for the JSON
- Used in: All commands that read JSON config files (create, excel2json)

## RDF/Semantic Web

**`rdf_constants.py`**

- DSP/Knora RDF namespace constants and prefixes
- Type aliases for rdflib nodes
- Namespace mappings for ontology operations
- Used in: validate-data command, ontology operations

**`rdflib_utils.py`**

- Serialize RDF graphs to JSON-LD
- Used in: validate-data command for SHACL validation

## Geolocation

**`geolocation_constants.py`**

- The supported coordinate reference systems (`CRS84`, `LV95`, `LV03`): codes, IRIs, ordinate names, bounds,
  and the optional elevation's name and range (`ELEVATION_NAME`, `ELEVATION_MIN`, `ELEVATION_MAX`)
- Single source shared by xmllib, XML parsing and xmlupload
- The geolocation shapes in `resources/validate_data/api-shapes.ttl` mirror this table. A unit test keeps them equal
- Used in: everywhere a geolocation is created, parsed, checked or uploaded

## DaSCH Project Admin Account

**`dsp_user_account_check.py`**

- Build the email of the project admin account (`dsp_admin_account_email`)
- Check the account of an upload (`check_for_dsp_employee_account_email_for_data_upload`):
  on a prod-like server, a DaSCH employee account (`@dasch.swiss`) must confirm the upload.
  In non-interactive mode, the upload stops. Other accounts and other servers pass without a check.
- Check the `--on-behalf-of-user` of a bulk data import (`check_on_behalf_of_user_for_data_import`):
  on a prod-like server, any user other than the project admin account must be confirmed.
  In non-interactive mode, the import stops.
- Used by: create (email builder), xmlupload (upload check), ingest-xmlupload (on-behalf-of check)

## Error Handling

**`exceptions.py`**

- Custom exception classes for user errors and system errors
- Used throughout: All modules for consistent error handling

## Architecture Principles: Utils vs. Commands

### The Core Principle: Commands Don't Import From Each Other

**Commands should NEVER import from other commands.**
If two commands need the same functionality, that functionality belongs in utils.
The one accepted exception is `ingest_xmlupload` → `xmlupload` (ADR 0006 at the repository root,
`docs/adr/0006-ingest-xmlupload-uses-bulk-data-import.md`). Do not extend it to other commands.

This architecture prevents tight coupling and makes commands independent, testable, and maintainable.

```text
✅ GOOD: Commands import from utils
commands/xmlupload/ ──→ utils/xml_parsing/
commands/create/    ──→ utils/json_parsing.py

❌ BAD: Commands import from each other
commands/xmlupload/ ──→ commands/create/some_helper.py
```

### When to Put Code in Utils

Code belongs in utils when:

1. **Multiple commands need it** - If 2+ commands use the same logic for API calls, parsing, or validation
2. **It handles shared input/output** - Processing files, user input, or API responses that multiple commands deal with
3. **It interacts with external services** - HTTP requests, database operations, file I/O that's used across commands
4. **It's a reusable transformation** - Date parsing, IRI validation, XML cleaning that's needed in multiple contexts

Code does NOT belong in utils when:

- It's specific to one command's business logic
- It orchestrates a workflow unique to that command
- It contains command-specific configuration or state
- It's only used once and unlikely to be reused

### Avoiding Interdependencies While Reducing Redundancy

The utils layer acts as a **shared foundation** that enables code reuse without creating dependencies between commands:

```text
Command Layer (independent):
  xmlupload/     validate-data/     create/     id2iri/

Utils Layer (shared foundation):
  xml_parsing/   data_formats/   json_parsing.py
```

**Key Rules:**

1. **Utilities are stateless** - No classes with behavior, only pure functions and data classes
2. **Utilities have clear contracts** - Well-defined inputs/outputs, consistent error handling
3. **Utilities are self-contained** - Don't depend on command-specific context or state
4. **Commands own their orchestration** - Utils provide building blocks, commands combine them into workflows

## General Guidelines for Reuse

**Validation Functions:**

- All validation functions return boolean or raise exceptions (no silent failures)
- Use validation functions before sending data to API
- Use `data_formats/` validators for all user input

**Parsing Functions:**

- All parsing functions raise user-friendly errors with context
- They act as anti-corruption layers between external data and internal models
- Always use `json_parsing.py` and `xml_parsing/` instead of writing your own parsing code

**Request Functions:**

- Never make direct HTTP requests without `dsp_vre/clients/request_utils.py`
- Ensures consistent logging and error handling. The commands own their retry loops.

**XML Processing:**

- XML parsing utilities are pipeline-oriented - use in sequence:
  1. `parse_clean_validate_xml.py` - Parse and validate
  2. `get_parsed_resources.py` - Transform to models
  3. `get_lookups.py` - Extract metadata
- Each stage has clear input/output contracts

## Pattern Summary

**When you see code duplication across commands:**

1. Extract the shared logic to an appropriate utils module
2. Make it stateless and self-contained
3. Give it a clear, single-purpose function
4. Update all commands to use the new utility
5. Both commands now share the implementation without depending on each other
