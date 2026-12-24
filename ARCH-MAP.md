---
dune_map: true
schema_version: 2
date: 2026-12-09
---

# ARCH-MAP.md

## Overview

DSP-TOOLS is a CLI (`dsp-tools`) that creates a DSP project's data model on a server and bulk-imports
data into it, plus a standalone `xmllib` library for programmatic XML-data-file authoring. `cli/` parses
arguments and dispatches each subcommand to its own module under `commands/`; commands share HTTP clients
(`clients/`, in the workspace package `dsp-vre`, which never imports `dsp_tools`), stateless helpers
(`utils/`), static schema/shape assets (`resources/`), and a common exception hierarchy (`error/`).
The two largest workflows are `create`/`get` (JSON project file ↔ server)
and `xmlupload`/`ingest-xmlupload` (XML data file → server, either in one pass or via an ingest-first
pipeline that sends one bulk data import). See `CONTEXT.md` (index) for vocabulary. Several CLAUDE.md files state that
commands must not import each other and that `utils`/`xmllib` must not import from `commands` —
this map found confirmed violations of both rules; see Conventions and each component's Boundary rules.

## Components

### cli

- **Paths**: `packages/dsp-tools/src/dsp_tools/cli/**`
- **Purpose**: Parses CLI arguments and dispatches each subcommand to its `commands/` implementation. Sole
  console-script entry point (`dsp-tools`).
- **Key entities**: `main`, `run`, `make_parser`, `call_requested_action`, `check_input_dependencies`,
  `ServerCredentials`; handler modules `call_action_files_only` and `call_action_with_network`
- **Public interface**: `entry_point.main()`/`run()`; the `cli.args` types `ServerCredentials`,
  `ValidationSeverity`, `ValidateDataConfig`, imported directly by 14 files under `commands/*`;
  `cli.utils.get_canonical_server_and_dsp_ingest_url`, imported by `commands/mapping/config_file.py`.
  `PathDependencies`, `ProhibitedPaths` and `NetworkRequirements` are used only inside `cli`.
- **Local-context kit**: `entry_point.py`, `create_parsers.py`, `call_action.py`,
  `call_action_files_only.py`, `call_action_with_network.py`, `args.py`, `CLAUDE.md`
- **Depends on**: every `commands/*` component except `excel2xml` (which has no CLI wiring), `error`,
  `setup` (ansi_colors, logger_config,
  warnings_config), `utils` (interactive, xml_parsing); true-external:
  the PyPI JSON API (version check), the DSP-API/ingest health endpoints, `docker`/`pip` subprocesses
- **Used by**: the `dsp-tools` executable (external); `commands/*` import `cli.args` back, and
  `mapping/config_file.py` imports `cli.utils` (see Boundary rules)
- **Boundary rules**:
    - A new command touches three wiring points: `create_parsers.py` (argparse), `call_action.py` (dispatch),
    and either `call_action_files_only.py` or `call_action_with_network.py` depending on whether it needs
    network/Docker access. `packages/dsp-tools/CONVENTIONS.md` names only the first of the pair — both are equally load-bearing.
    (enforcement: review)
    - `commands/*` importing `cli.args` (14 files) and `mapping/config_file.py` importing `cli.utils` is an
    inverted dependency (the callee layer reaching into the caller layer); tolerated today, not to be
    extended. (enforcement: docs-only; an import-linter contract could make it static-analysis)
- **Durable state**: none — validates paths, then delegates writes to `commands/*`.
- **Fingerprint**: `bd6936b08c60`

### clients

- **Paths**: `packages/dsp-vre/src/dsp_vre/clients/**`
- **Purpose**: Generic HTTP clients (a `Protocol` + a `*Live` implementation per domain) for DSP-API endpoints,
  including the ingest routes under `/ingest/`: auth, connection, project, resource, value, list, ontology,
  permissions, group/user, legal-info, mapping, migration, bulk data import, metadata, ingest.
  Part of the package `dsp-vre`; the shared HTTP helpers (`request_utils.py`: logging, retries, `USER_AGENT`)
  live here too.
- **Key entities**: `AuthenticationClient`/`AuthenticationClientLive`, `Connection`/`ConnectionLive`,
  `ResourceClient`/`ResourceClientLive`, `ProjectClient`/`ProjectClientLive`, `GroupClient`/`GroupClientLive`,
  `UserClient`/`UserClientLive`, `OntologyGetClient`/`OntologyCreateClient`, `LegalInfoClient`,
  `BulkIngestClient`, `DspIngestClientLive`, `DataImportClient`/`DataImportClientLive`,
  `IngestErrorDetails`, `parse_ingest_error`, `FailedIngestFile`, `parse_failed_files_csv`, `FileIngestError`,
  `RequestParameters`, `should_retry_request`, `retries_are_off`, `DspVreBaseError`,
  `DspVreUserError`, `DspVreInternalError`, `notify`
- **Public interface**: the names re-exported in `clients/__init__.py` (`__all__`), and each domain's
  `Protocol` plus its `*Live` class, imported and instantiated directly by the command that needs it — no
  factory or registry. Plus `clients/exceptions.py` (own hierarchy under `DspVreBaseError`, for example
  `BadCredentialsError`, `PermanentConnectionError`, `DspApiRequestError`, `ProjectNotFoundError`,
  `FatalNonOkApiResponseCodeError`), `clients/request_utils.py` (also used by dsp-tools commands for their own
  retries) and `clients/client_warnings.py`.
  Plus `clients/ingest_error.py` (not in `__all__`, imported from the module): it parses the error body and
  the `failed.csv` of the ingest service (error ID = `correlation_id`, `error_code`, `message`), cleaned for the
  terminal.
- **Local-context kit**: `CLAUDE.md`, `request_utils.py`, `exceptions.py`, `connection_live.py`,
  `authentication_client_live.py`, `resource_client_live.py`
- **Depends on**: true-external only: `requests`, `rdflib`, `regex` (declared in
  `packages/dsp-vre/pyproject.toml`); the DSP-API server, including its ingest routes under `/ingest/`. No `dsp_tools` import.
- **Used by**: `error` (`exceptions.py` imports the two base classes), `create`, `get`, `validate-data`, `xmlupload`,
  `ingest-xmlupload` (incl.
  resume and `delete-data-import`), `other-commands` (mapping, migration, start_stack), `setup` (`warnings_config.py` imports
  `client_warnings`), `legacy_models` (`projectContext.py` imports `Connection`), `dsp-vre`
  (`_create/`, `_session.py`, `_project/`, `_permissions/`, `_server_errors.py`), `tests`
- **Boundary rules**:
    - Never imports `dsp_tools`. (enforcement: static-analysis, ruff `TID251` banned-api in
    `packages/dsp-vre/pyproject.toml`, plus `test_no_dsp_tools_import.py`, which imports every module
    in a fresh interpreter)
    - Logs only through the standard logger `dsp_vre` (`logging.getLogger(__name__)`), never loguru or
    `print`. A notice for the user of a long operation is written only with `notify()` (`request_utils.py`):
    it goes to the private, non-propagating logger `dsp_vre.notices` at INFO, plus one record on the
    module logger. (enforcement: static-analysis for loguru, ruff `TID251`; review for notices, `_notices` is
    private to `request_utils.py`; docs-only for `print`, `clients/CLAUDE.md`)
    - Messages and exceptions name no dsp-tools commands; dsp-tools adds such hints where it catches the
    exception. (enforcement: docs-only, `clients/CLAUDE.md`)
    - A new client is added by dropping a `<domain>_client.py` (Protocol) + `<domain>_client_live.py` (Live)
    pair into `clients/`, per `clients/CLAUDE.md`'s naming convention, and by re-exporting the names that
    callers import from `clients` in `__init__.py`. Older files (`ingest.py`, `bulk_ingest_client.py`,
    `group_user_clients.py`, `migration_clients.py`, `ontology_clients.py`) do not follow the pattern.
    (enforcement: docs-only)
    - Ingest answers 401 (not 403) for missing write access, so the ingest clients map both 401 and 403
    to `BadCredentialsError`; every other client handles 401 only in the authentication client.
    (enforcement: docs-only, `clients/CLAUDE.md`)
    - The env var `DSP_VRE_NO_RETRY=true` turns off the retries of `should_retry_request` and the upload retry of
    `xmlupload` (set in the CI workflows). `retries_are_off()` is its only reader. The urllib3 retries of the
    sessions (connection errors, and the 500/503 status retry of `BulkIngestClient`) stay on.
    (enforcement: docs-only, `.env.example`)
    - An ingest client never loses the error body to a urllib3 status retry: `DspIngestClientLive` has no
    `status_forcelist` (dsp-tools `DspIngestAssetClient` retries a 500 by its `error_code`), and
    `BulkIngestClient` sets `raise_on_status=False`. (enforcement: review, the `Retry` tests in
    `test_ingest.py` and `test_bulk_ingest_client.py`)
- **Durable state**: `AuthenticationClientLive._token` (bearer-token cache, single writer `_get_token()`,
  per-instance). `ConnectionLive.session` is a class-level default `Session()` that all instances share
  until `_renew_session()` replaces it per instance; `__post_init__` and `_renew_session()` both write its
  headers — two writers on a shared mutable default.
- **Fingerprint**: `107778b9f63e`

### create

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/create/**`
- **Purpose**: Reads a JSON project-definition file and creates the project (ontologies, lists, groups,
  users, permissions, legal metadata) on a DSP server. Pipeline: `parsing/` → `models/` → `serialisation/` →
  `create_on_server/`. After parsing, `admin_account_check.py` checks that the file defines
  `<shortname>@admin.dasch.swiss` with project-admin rights: it raises on prod-like servers and warns
  elsewhere.
- **Key entities**: `create()`, `parse_and_validate_project()`, `parse_project()`, `parse_ontology()`,
  `ParsedProject`, `ParsedOntology`, `serialise_ontology_graph_for_request()`, `create_project()`,
  `create_all_classes()`, `add_all_cardinalities()`, `check_dsp_admin_account_exists()`
- **Public interface**: `create.create()`, `project_validate.validate_project_only()`,
  `lists_only.create_lists_only()` — called from `cli/call_action_with_network.py`.
- **Local-context kit**: `CLAUDE.md`, `packages/dsp-tools/docs/developers/architecture/create-command.md`, `create.py`,
  `project_validate.py`, `parsing/parse_project.py`, `create_on_server/classes.py`, `admin_account_check.py`
- **Depends on**: `clients` (Authentication/Ontology/Group/User/Permissions/List/Project/LegalInfo),
  `resources` (schema/project.json), `utils` (incl. `dsp_user_account_check`, `data_formats.uri_util`),
  `error`, `setup`, `cli` (`cli.args.ServerCredentials` — inverted, see the `cli` entry)
- **Used by**: `cli` (the three public functions); `validate-data` (reaches into
  `create.models.create_problems` and `create.communicate_problems` — see Boundary rules)
- **Boundary rules**:
    - `validate-data` imports `create`'s internal `models/create_problems.py` (4 files) and
    `communicate_problems.py` directly, bypassing `create.py`'s public interface. (enforcement: docs-only;
    one instance of the repo-wide pattern in Conventions)
    - A new pipeline stage means adding a `parsing/parse_*.py` function, a `models/` model, and a
    `create_on_server/*.py` module, then wiring each in by hand into `create.py`'s `_execute_create()` and
    `project_validate.py`'s `_complex_parsed_project_validation()` — no reserved-path auto-discovery.
    (enforcement: review)
    - Every entry point that consumes a `ParsedProject` calls `check_dsp_admin_account_exists()` itself
    (today `create()` and `validate_project_only()`; `--lists-only` parses no users and skips it). The check
    stays outside `parse_and_validate_project()` because it depends on the server and fails fast instead of
    collecting problems. (enforcement: docs-only, `create/CLAUDE.md`; tests cover the function, not the
    wiring)
- **Durable state**: writes only to the DSP server (project, lists, groups, users, ontologies, classes,
  properties, cardinalities, DOAPs, legal-info) — one dedicated `create_on_server/*.py` module per resource
  type, sequenced for dependencies (single writer per type). No local file writes besides reading the input.
- **Fingerprint**: `b1c6f2b1c9d1`

### get

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/get/**`
- **Purpose**: Reads a project (ontologies, permissions) from a DSP server and writes it back out as a JSON
  project-definition file — the read-side counterpart to `create`.
- **Key entities**: `get_project()`, `get_default_permissions()`, `Project`, `Group`, `Ontology` (in this
  component's own `legacy_models/` subfolder)
- **Public interface**: `get.get_project()` — the only function called from outside
  (`cli/call_action_with_network.py`).
- **Local-context kit**: `CLAUDE.md`, `get.py`, `get_permissions.py`, `get_permissions_legacy.py`,
  `models/permissions_models.py`, `legacy_models/project.py`, `legacy_models/user.py`
- **Depends on**: `clients` (Connection, Authentication, Permissions, request_utils), `error`, top-level
  `legacy_models` (LangString, DateTimeStamp), `utils` (iri_util), `cli` (`cli.args` — inverted, see the
  `cli` entry)
- **Used by**: `cli` (calls `get.get_project()`); top-level `legacy_models/projectContext.py` reaches into
  this component's `legacy_models/` subfolder (see Boundary rules); test-only:
  `create/test_admin_account_check.py` (`User`), `integration/commands/test_get_project.py` and
  `unittests/commands/get/test_project_legacy.py` (`Project`), and the legacy E2E tests under
  `packages/dsp-tools/test/legacy_e2e/commands/project/` (`User`, `Group`, `Ontology`, `ResourceClass`, `PropertyClass`,
  `ListNode`)
- **Boundary rules**:
    - One confirmed reach-in into this component's internal `legacy_models/` subfolder, bypassing `get.py`:
    top-level `legacy_models/projectContext.py` imports `Group`/`Project` directly. (enforcement: docs-only,
    `get/CLAUDE.md`)
    - Through `projectContext.py`, every `xmlupload` and `ingest-xmlupload` run calls
    `Project.getAllProjects` and `Group.getAllGroups`: a change to these methods can break both upload
    commands, though neither imports `get`. (enforcement: docs-only, `get/CLAUDE.md`)
    - Tests reach past `get_project()`: `test_get_permissions.py` imports 10 private helpers of
    `get_permissions.py`, `test_get_permissions_legacy.py` imports `_parse_default_permissions`, and the
    tests listed under Used by import `legacy_models` classes directly. (enforcement: review)
    - The `users` section that `get` writes is read back by `create`'s `_parse_one_user`
    (`legacy_models/user.py` says so), and `create`'s tests check that `get`'s output passes the
    admin-account check. This is a get→create file-format contract, not an import. (enforcement: docs-only)
- **Durable state**: reads DSP server state; writes exactly one local JSON file at the user-given
  `outfile_path` (single writer: `get.py`'s `json.dump` call).
- **Fingerprint**: `a404522e22cd`

### excel2json

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/excel2json/**`
- **Purpose**: Converts a folder of Excel files into a JSON project-definition file, or just its
  lists/resources/properties section. Six CLI entry points: `excel2json`, `old-excel2json`, `excel2lists`,
  `old-excel2lists`, `excel2resources`, `excel2properties`.
- **Key entities**: `excel2json()`, `old_excel2json()`, `excel2lists()`, `excel2resources()`,
  `excel2properties()`, `_sort_project_dict()`, `ordered_keys`, `check_unpaired_label_and_comment_cells()`,
  `UnpairedLabelAndCommentProblem`
- **Public interface**: one top-level function per file (`project.excel2json`/`old_excel2json`,
  `lists/make_lists.excel2lists`, `old_lists.old_excel2lists`, `resources.excel2resources`,
  `properties.excel2properties`), plus `old_lists.validate_lists_section_from_project`, which `cli` calls for
  `create --lists-only --validate-only`.
- **Local-context kit**: `CLAUDE.md`, `project.py`, `json_header.py`, `resources.py`, `properties.py`, `utils.py`,
  `lists/make_lists.py`
- **Depends on**: `utils` (data_formats, json_parsing), `resources/schema` (properties-only.json,
  resources-only.json, lists-only.json), `error`. No `cli` and no other command.
- **Used by**: `mapping/parse_excel.py` (reach-in, see Boundary rules), `cli`
- **Boundary rules**:
    - `mapping/parse_excel.py` imports `excel2json.exceptions.InvalidFileFormatError` and `excel2json.utils`
    helpers directly — a cross-command import violating the "commands never import other commands" rule
    stated in `utils/CLAUDE.md` and `packages/dsp-tools/CONVENTIONS.md`. (enforcement: docs-only)
    - New top-level JSON field: `_sort_project_dict()` in `project.py` raises `UnreachableCodeError` on any key
    absent from its `ordered_keys` list — a new field must be added there or the run errors at runtime (the
    trap that caused `data_license` to be missed once). Nothing lints or tests `ordered_keys` against the
    schema today, so this only catches a miss when the code path actually runs. (enforcement: review)
    - New section: its own module returning `(section, success)`, or `(section, overrules, success)` if it
    carries permission overrules (as resources and properties do). It is wired by hand into
    `_create_project_json()` and `_old_create_project_json()`, and its key goes into `ordered_keys`.
    (enforcement: review)
    - Label and comment rules: the Excel checks (`label_en`/`comment_en` required, each non-English label paired
    with a comment, and the reverse) repeat the rule that the schema definitions `langstring_with_en` and
    `matching_label_and_comment_languages` own. The schema stays the authority: it also validates the output.
    `test/unittests/json_schema/test_labels_and_comments.py` fails if `languages` in `utils.py` and the
    languages of the schema rule differ (enforcement: static-analysis). That `en` is required and that the
    languages pair is not cross-checked against the schema (enforcement: review).
- **Durable state**: reads `.xlsx` files from a user folder; each CLI entry point writes its own JSON output
  file at the path the user gives (one writer per output file, no shared state).
- **Fingerprint**: `9c8fc7e1b4f6`

### validate-data

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/validate_data/**`
- **Purpose**: SHACL-validates parsed resources against the project's ontology before upload — standalone
  (`validate-data`) or called from within `xmlupload`/`ingest-xmlupload`.
- **Key entities**: `validate_data()`, `validate_parsed_resources()`, `ShaclCliValidator`,
  `ShaclValidationOutOfMemoryError`, `CardinalitiesThatMayCreateAProblematicCircle` (reused from `create`)
- **Public interface**: `validate_data.validate_data()` (standalone CLI) and
  `validate_data.validate_parsed_resources()` (called from `xmlupload`/`ingest_xmlupload`).
- **Local-context kit**: `CLAUDE.md`, `validate_data.py`, `prepare_data/prepare_data.py`,
  `shacl_cli_validator.py`, `sparql/cardinality_shacl.py`
- **Depends on**: `clients` (Ontology/List/Metadata/LegalInfo/Authentication/Project), `create`
  (`models.create_problems`, `communicate_problems` — reach-in), `xmlupload` (`models.rdf_models`,
  `make_rdf_graph.constants` — reach-in), `cli` (`cli.args` — inverted), `resources/validate_data` (SHACL
  shapes, `shacl-cli-image.yml`), `utils`, `error`, `setup`, top-level `legacy_models`
- **Used by**: `cli` (calls `validate_data.validate_data()`); `xmlupload`, `ingest-xmlupload` (both call
  `validate_parsed_resources`); `utils/xml_parsing/get_parsed_resources.py` reaches into `mappers.py` (see
  Boundary rules)
- **Boundary rules**:
    - Imports `create.models.create_problems.CardinalitiesThatMayCreateAProblematicCircle` and
    `create.communicate_problems` directly from `create` — a reach-in in the opposite direction from
    `create`'s own Boundary-rules note. (enforcement: docs-only)
    - Two-way coupling with `xmlupload`: `validate_data/constants.py` and `mappers.py` import
    `xmlupload.models.rdf_models.RDFPropTypeInfo` and `make_rdf_graph/constants.py`, while `xmlupload` calls
    back into `validate_data.validate_parsed_resources()`. (enforcement: docs-only)
    - `utils/xml_parsing/get_parsed_resources.py` reaches into `mappers.py` (`XML_TAG_TO_VALUE_TYPE_MAPPER`,
    `PLACEHOLDER_TYPE_TO_FILE_TYPE_MAPPER`), so the shared XML parser depends on a command's internals: a
    new XML value tag added in `mappers.py` changes parsing for every command. (enforcement: docs-only)
    - New SHACL shape/constraint: use the `add-shacl-shape` skill; `CLAUDE.md`'s "Test-data conventions"
    section is a hard requirement regardless (testdata fixtures, e2e `expected_*`/`report_*`/`extracted_*`
    pairs). (enforcement: review)
- **Durable state**: reads SHACL shape files (`resources/validate_data/*.ttl`) and
  `resources/validate_data/shacl-cli-image.yml`, ontology/lists/metadata/legal-info fetched from the
  server, and the local XML input; writes temporary RDF files for Docker communication (auto-cleaned).
  Writes user-visible output next to the XML file, one writer each: `<stem>_validation_<severity>.csv`
  when there are many problems, `<timestamp>_validation_result.ttl`/`_shacl.ttl`/`_data.ttl` on unexpected
  results, and a `graphs/` directory when `save_graphs` is set.
- **Fingerprint**: `f739ec14f050`

### xmlupload

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/xmlupload/**`
- **Purpose**: Uploads resources described in an XML file to a DSP server in one pass. Pipeline: XML →
  `ParsedResource` (XSD-validated) → `ProcessedResource` → RDF graph → API calls.
- **Key entities**: `xmlupload()`, `execute_upload()`, `UploadConfig`, `ProcessedResource`,
  `TYPE_TRANSFORMER_MAPPER`, `RDFPropTypeInfo`, `AssetClient`, `DspIngestAssetClient`
- **Public interface**: `xmlupload.xmlupload()` (CLI entry), plus `execute_upload.execute_upload()` and
  `upload_config.UploadConfig`, which `resume-xmlupload` calls directly (see Boundary rules).
  `ingest-xmlupload` reuses its preparation, graph-building and copyright-holder code
  (see ADR 0006). `models/upload_clients.py` holds the `AssetClient` implementations: `DspIngestAssetClient` wraps
  `clients.DspIngestClientLive`.
- **Local-context kit**: `CLAUDE.md`, `xmlupload.py`, `execute_upload.py`, `upload_config.py`,
  `prepare_xml_input/prepare_xml_input.py`, `make_rdf_graph/make_values.py`, `models/processed/values.py`
- **Depends on**: `clients`, `utils` (incl. `dsp_user_account_check`, `data_formats.geolocation_util`),
  `error`, `setup`, top-level `legacy_models`, `validate-data` (`validate_parsed_resources`), `cli`
  (`cli.args` — inverted, see the `cli` entry)
- **Used by**: `cli` (calls `xmlupload.xmlupload()` and builds `upload_config.UploadConfig`); `utils`
  (`replace_id_with_iri.py`, `xml_parsing/get_lookups.py` reach into this component's internals — see the
  `utils` entry); `ingest-xmlupload` (heavy reach-in, see Boundary rules); `validate-data` (two-way, see that
  entry)
- **Boundary rules**:
    - `ingest_xmlupload` reuses the preparation (`prepare_xml_input/`, `models/`), the graph builders
    (`make_rdf_graph/`), `upload_copyright_holders`, `resolve_project_default_authorship`,
    `transform_server_url_to_foldername` and `write_id2iri_mapping`, but not `execute_upload()`.
    ADR 0006 accepts this reuse: both commands must produce the same data, and the parity e2e test
    (`test/e2e/commands/ingest_xmlupload/test_ingest_xmlupload_parity.py`) checks it. (enforcement: review)
    - `resume_xmlupload` bypasses the `xmlupload()` entry point and calls `execute_upload()` and `models/`
    (upload_clients, upload_state) directly. `packages/dsp-tools/CONVENTIONS.md` accepts this import:
    `resume_xmlupload` continues an interrupted `xmlupload` with the state that `xmlupload` saved. (enforcement: review)
    - New value/property type touches six places: a `KnoraValueType` member
    (`utils/xml_parsing/models/parsed_resource.py`, outside this component), a `TYPE_TRANSFORMER_MAPPER`
    entry (`prepare_xml_input/get_processed_resources.py`), usually a transformer function in
    `prepare_xml_input/transform_input_values.py` (widen `InputTypes` for a new parsed shape), a
    `Processed*` dataclass (`models/processed/values.py`), an `RDFPropTypeInfo` constant plus an
    `RDF_LITERAL_PROP_TYPE_MAPPER` entry (`make_rdf_graph/constants.py`), and a case in
    `_make_one_value_graph` (`make_rdf_graph/make_values.py`). (enforcement: docs-only)
- **Durable state**: reads the XML input file; writes resources to the DSP server; writes a resumable-state
  pickle at `~/.dsp-tools/xmluploads/<server>/resumable/latest.pkl` (path from `upload_config.py`) when a
  stash is still pending, or when the upload stops early (`--interrupt-after`, Ctrl-C, a permanent connection
  error or timeout, bad credentials). `execute_upload` deletes it on success, or when only failed resources
  remain. Single writer: `handle_errors.save_upload_state`, reached from `execute_upload` through
  `_report_incomplete_upload` and `persist_state_for_resume`; read by `resume_xmlupload`. On every run,
  writes an ID→IRI mapping JSON twice: `./id2iri_<shortcode>_<server>_<ts>.json` and
  `~/.dsp-tools/id2iri/id2iri_<ts>_<shortcode>_<server>.json`.
- **Fingerprint**: `6908d40a9f9a`

### ingest-xmlupload

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/ingest_xmlupload/**`,
  `packages/dsp-tools/src/dsp_tools/commands/resume_xmlupload/**`
- **Purpose**: The split upload workflow: `upload-files` → `ingest-files` → `ingest-xmlupload`. The last step is
  for system admins and sends the whole project as one bulk data import (client-minted IRIs, one JSON-LD
  payload file, no resume, no incremental upload; `delete-data-import` removes a task left on the server).
  `resume-xmlupload` resumes only an interrupted `xmlupload`. See ADR 0006.
- **Key entities**: `upload_files()`, `ingest_files()`, `ingest_xmlupload()`, `delete_data_import()`,
  `resume_xmlupload()`
- **Public interface**: one function per CLI subcommand (`upload_files.upload_files`,
  `ingest_files.ingest_files`, `create_resources.upload_xml.ingest_xmlupload`,
  `resume_xmlupload.resume_xmlupload.resume_xmlupload`, `delete_data_import.delete_data_import`).
- **Local-context kit**: `upload_files/CLAUDE.md`, `ingest_files/ingest_files.py`,
  `create_resources/upload_xml.py`, `resume_xmlupload/resume_xmlupload.py`, and from `xmlupload`:
  `CLAUDE.md`, `upload_config.py`, `execute_upload.py` (`resume-xmlupload` uses an `UploadConfig` to locate
  the pickle and calls `execute_upload()`). `bulk_import/run_import.py` holds the task lifecycle,
  `bulk_import/report_failure.py` reports a failed import,
  `bulk_import/check_legal_info.py` stops the import before any server write if a file has no legal info.
  `upload_files/upload_files.py` is left out: `upload_files/CLAUDE.md` describes its flow.
- **Depends on**: `clients` (AuthenticationClientLive, BulkIngestClient, `UploadFailure`, DspIngestClientLive,
  DataImportClientLive, LegalInfo/List/Project clients, `ingest_error`), `xmlupload` (execute_upload, models incl. `DspIngestAssetClient`,
  prepare_xml_input, make_rdf_graph, upload_config — heavy reuse), `validate-data`, `cli` (`cli.args` —
  inverted, see the `cli` entry), `utils`
  (incl. `dsp_user_account_check`), `setup` (ansi_colors), `error`
- **Used by**: `cli` (calls each CLI subcommand's function)
- **Boundary rules**:
    - New ingest step: add a module under the relevant subpackage exposing one public function, wire it into
    `cli/create_parsers.py` + `cli/call_action_with_network.py`, and reuse `commands/xmlupload`'s
    preparation and graph-building code rather than duplicating it. The imports from `commands/xmlupload/` are
    accepted: `ingest-xmlupload` is the bulk variant of `xmlupload` (ADR 0006). (enforcement: review)
- **Durable state**: writes uploaded bitstreams to ingest under `/ingest/` on the DSP-API server; writes/reads
  `mapping-<shortcode>.csv` in the working directory (rotated on rewrite; single writer `ingest_files.py`,
  single reader `apply_ingest_id.py`); writes `failed-<shortcode>.csv` (the `failed.csv` of the server, rotated
  on every run of `ingest-files`, single writer `ingest_files.py`, single reader `apply_ingest_id.py`); both names
  come from `csv_files.py`; reads the resumable pickle that `commands/xmlupload`
  writes (resume finds its path through `UploadConfig`); writes optional failure-report CSVs past a threshold;
  `ingest-xmlupload` writes `UnusedMediaUploaded.csv` / `FilesNotInMapping.csv`
  (`create_resources/user_information.py`); and writes the payload (`_payload.jsonld`), `_id2iri.json` and `<shortcode>_<import_id>_error.txt`
  files to `~/.dsp-tools/data-imports/<server>/` (paths from `bulk_import/payload_files.py`). On success it removes the
  payload and `_id2iri.json`, and writes `./id2iri_<shortcode>_<server>_<ts>.json`.
- **Fingerprint**: `55e01817ce9b`

### other-commands

- **Paths**: `packages/dsp-tools/src/dsp_tools/commands/id2iri.py`, `packages/dsp-tools/src/dsp_tools/commands/update_legal/**`,
  `packages/dsp-tools/src/dsp_tools/commands/mapping/**`, `packages/dsp-tools/src/dsp_tools/commands/start_stack/**`,
  `packages/dsp-tools/src/dsp_tools/commands/migration/**`, `packages/dsp-tools/src/dsp_tools/commands/excel2xml/**`
- **Purpose**: Six small, largely independent commands bundled into one entry: `id2iri` (ID→IRI replacement
  in XML), `update-legal` (migrates legal metadata to bitstream attributes), `mapping config`/`update`
  (replaces an ontology's external mappings from Excel), `start-stack`/`stop-stack` (local DSP stack via
  Docker), `migration` (all-in-one export/import), and `excel2xml` (deprecated library, superseded by
  `xmllib`).
- **Key entities**: `id2iri()`, `update_legal_metadata()`, `mapping_update()`, `StackHandler`, `migration()`
- **Public interface**: per command a main function/class, plus helpers that `cli` imports directly
  (`mapping.config_file`, the `migration` step functions and `InvalidMigrationConfigFileError`,
  `update_legal.models`, `start_stack.StackConfiguration`); `excel2xml` additionally exposes ~20 `make_*prop`
  helpers as a library surface (no CLI subcommand of its own). `excel2xml/excel2xml_cli.py`'s `excel2xml()`
  is referenced by nothing (dead code; vulture excludes the directory).
- **Local-context kit**: `update_legal/CLAUDE.md`,
  `packages/dsp-tools/docs/developers/architecture/migration-command.md`, plus
  one main module per command — treated as six small kits rather than one shared budget, since the six share
  no code with each other.
- **Depends on**: `utils`, `error`, `setup` (ansi_colors: mapping, migration), `cli` (mapping:
  `cli.args.ServerCredentials` and `cli.utils` — inverted, see the `cli` entry), `xmllib` (update_legal,
  excel2xml — including a reach-in into `xmllib.internal`), top-level `legacy_models` (excel2xml),
  `clients` (mapping, migration; start_stack uses `clients.request_utils`), `resources` (start_stack
  Compose/template files), `excel2json`
  (`mapping/parse_excel.py` reach-in, see Boundary rules), Docker/subprocess (start_stack)
- **Used by**: `cli` (each of the five CLI-wired commands); `packages/dsp-tools/src/dsp_tools/__init__.py` imports
  `excel2xml`
  unconditionally at package init; `utils/data_formats/shared.py` imports
  `excel2xml.propertyelement.PropertyElement` (reach-in)
- **Boundary rules**:
    - `mapping/parse_excel.py` imports from `excel2json` (see that entry) — the one cross-command import
    among these six. (enforcement: docs-only)
    - `excel2xml/excel2xml_lib.py` imports `xmllib.internal.input_converters`, a reach-in into `xmllib`'s
    internals (see that entry). (enforcement: docs-only)
    - `utils/data_formats/shared.py` importing `commands.excel2xml.propertyelement.PropertyElement` is an
    inverted reach-in (utils depending on a command). (enforcement: docs-only)
    - Not a reserved "small command" slot: a new small command is wired exactly like any other command
    (`create_parsers.py` + `call_action.py` + `call_action_files_only.py`/`call_action_with_network.py`).
    `excel2xml` is the one exception, with no CLI wiring at all (deprecated, library-only).
    (enforcement: review)
- **Durable state**: `update_legal` (reads XML, writes `*_updated` XML and a problems CSV), `mapping` (reads
  Excel, writes ontology mappings to the server; `config` writes a config template), `start_stack` (copies
  resources into `~/.dsp-tools/start-stack`, renders templates there, manages containers), `migration`
  (writes `export-<shortcode>.zip` and `migration-references-<shortcode>.json` under
  `~/.dsp-tools/migration/` by default, plus a config template), `id2iri` (reads XML + JSON mapping file,
  writes XML), `excel2xml` (none — pure library).
- **Fingerprint**: `af1640f1909a`

### xmllib

- **Paths**: `packages/dsp-tools/src/dsp_tools/xmllib/**`
- **Purpose**: Public API library for programmatic XML-data-file creation, meant for user scripts and the
  external `0854-daschland-scripts` repo, independent of the rest of dsp-tools.
- **Key entities**: `Resource`, `XMLRoot`, `AudioSegmentResource`, `LinkResource`, `RegionResource`,
  `VideoSegmentResource`, `LicenseRecommended`/`LicenseOther`, `GeolocationCoordinates`
  (`GeographicCRS84`/`ProjectedLV95`/`ProjectedLV03`), `SourceProvenance`, value checkers/converters
- **Public interface**: everything explicitly re-exported (`as`-aliased) in `xmllib/__init__.py` — general
  helpers, config/enum types, resource models, license classes, geolocation coordinate classes,
  `SourceProvenance`, value checkers/converters.
- **Local-context kit**: `CLAUDE.md`, `__init__.py`, `models/root.py`, `models/res.py`,
  `internal/serialise_resource.py`, `general_functions.py`
- **Depends on**: `lxml`, `pandas`, `regex`, `loguru`, `typing_extensions` (true-external);
  `dsp_tools.error`, `dsp_tools.setup`, `dsp_tools.utils.data_formats` (geolocation_util, uri_util),
  `dsp_tools.utils.xml_parsing` (in-process — see Boundary rules)
- **Used by**: `other-commands` (excel2xml, update_legal), `setup/warnings_config.py` (reach-in),
  `packages/dsp-tools/src/dsp_tools/__init__.py`, `docs` (mkdocstrings), external user scripts, the
  `0854-daschland-scripts`
  repo
- **Boundary rules**:
    - xmllib does not import dsp-tools internals (ADR 0002). The only exception: shared constants and
    data-format utilities from `dsp_tools.utils` (today `utils/data_formats/geolocation_util.py` and
    `utils/data_formats/uri_util.py`; `utils/geolocation_constants.py` only transitively).
    - **Stated rule violated**: 7 files import from `dsp_tools.error`, `dsp_tools.setup`, or
    `dsp_tools.utils.xml_parsing`: `internal/{exceptions,serialise_resource,serialise_values,
    xmllib_warnings,xmllib_warnings_util}.py`, `models/internal/file_values.py`, `models/root.py`.
    (enforcement: docs-only; ruff `TID` is on, but no `banned-api` config exists)
    - Callers that bypass `__init__.py`: `setup/warnings_config.py` (`internal.xmllib_warnings`),
    `commands/excel2xml/excel2xml_lib.py` (`internal.input_converters`, `general_functions`), and
    `commands/update_legal/{models,xml_operations}.py` (`general_functions`,
    `models.licenses.recommended.License`). (enforcement: docs-only)
    - New helper: add to `general_functions.py`/`value_checkers.py`/`value_converters.py` or a new `models/`
    class, then explicitly re-export it via `from .module import X as X` in `__init__.py`.
    (enforcement: review)
- **Durable state**: none persistent — writes XML files on demand (`models/root.py`) and, if
  `XMLLIB_WARNINGS_CSV_SAVEPATH` is set, a warnings CSV (single writer: `internal/xmllib_warnings_util.py`).
- **Fingerprint**: `bd2db111b7be`

### utils

- **Paths**: `packages/dsp-tools/src/dsp_tools/utils/**`
- **Purpose**: Shared, stateless helpers used by every command: XML parsing (`xml_parsing/`), data-format
  checks (`data_formats/`), JSON parsing, interactive prompts, RDF constants,
  the geolocation CRS table, elevation range and checks (`geolocation_constants.py`,
  `data_formats/geolocation_util.py`), and
  the DaSCH-employee-account check for uploads (`dsp_user_account_check.py`).
- **Key entities**: `parse_clean_validate_xml`, `get_parsed_resources`,
  `replace_id_with_iri`, `rdf_constants`, `geolocation_constants`, `get_geolocation_problem`,
  `dsp_admin_account_email`, `check_for_dsp_employee_account_email_for_data_upload`
- **Public interface**: every file is directly importable; there is no `__init__.py` gate.
- **Local-context kit**: `CLAUDE.md`, `json_parsing.py`, `xml_parsing/parse_clean_validate_xml.py`,
  `data_formats/shared.py`, `geolocation_constants.py`
- **Depends on**: `error`, `setup`, top-level `legacy_models` (correctly
  directioned); `commands/excel2xml`, `commands/xmlupload`, `commands/validate_data` (see
  Boundary rules — incorrectly directioned)
- **Used by**: `cli`, every command (incl. `excel2xml`), `xmllib`. `error`, `setup`,
  `legacy_models` and `resources` do not import `utils`.
- **Boundary rules**:
    - **`utils` importing from `commands/` is a structural inversion** — 4 files, 7 import sites:
    `data_formats/shared.py`
    (`commands.excel2xml.propertyelement`), `replace_id_with_iri.py` (`commands.xmlupload.iri_resolver`,
    `richtext_id2iri`), `xml_parsing/get_lookups.py` (`commands.xmlupload.models.permission`,
    `permissions_parsed`), `xml_parsing/get_parsed_resources.py` (`commands.validate_data.mappers`). Since
    every command also imports `utils`, this is a real circular-dependency risk today, only avoided because
    Python resolves imports lazily. (enforcement: docs-only; the single highest-value finding in this map for
    a `dune-grill` ADR — move these types into `utils/` itself or a neutral shared module)
    - One instance of a repo-wide pattern — see the banned-constructs table in Conventions.
    - New shared helper: drop a file into `utils/` or a subpackage; no registration needed.
    (enforcement: structure)
    - `geolocation_constants.py` (the CRS table and the elevation range `ELEVATION_MIN`/`ELEVATION_MAX`) is
    mirrored by `resources/validate_data/api-shapes.ttl`; a unit test (`test_api_shapes_geolocation.py`) keeps
    their bounds equal. (enforcement: static-analysis)
- **Durable state**: none. The only file write is the user-facing `xsd_validation_errors.csv`
  (`parse_clean_validate_xml.py`, more
  than 50 XSD errors).
- **Fingerprint**: `29d2e1da209f`

### resources

- **Paths**: `packages/dsp-tools/src/dsp_tools/resources/**`, `src/dsp_tools/resources/schema/**` (copy of `schema/`
  at the old URL path)
- **Purpose**: Static, non-Python assets: the project-definition JSON Schema family and the XML data-file
  XSD, SHACL shapes for validate-data, start-stack's Docker Compose/config templates, the pinned stack image
  versions (`versions.env`), and the SHACL-CLI image pin (`shacl-cli-image.yml`). No code of its own.
- **Key entities**: `project.json`, `properties-only.json`, `resources-only.json`, `lists-only.json`,
  `data.xsd`, `api-shapes.ttl`, `docker-compose.yml`, `versions.env`, `shacl-cli-image.yml`
- **Public interface**: the files themselves are the contract (JSON Schema, XSD, SHACL shapes,
  Compose/template files). The GitHub raw `main` URLs of `schema/project.json` and `schema/data.xsd`
  (path `packages/dsp-tools/src/dsp_tools/resources/schema/`) are hard-coded as `$schema`/schemaLocation in
  `get.py`, `excel2json/models/json_header.py`, `xmllib/models/root.py` and `excel2xml_lib.py`, so renaming
  or moving them breaks user files. Files made before the uv workspace use the old URL path
  `src/dsp_tools/resources/schema/`, which a copy at the repository root keeps valid.
- **Local-context kit**: `schema/project.json`, `schema/data.xsd`, `validate_data/api-shapes.ttl`,
  `start-stack/docker-compose.yml`, `start-stack/versions.env`,
  `packages/dsp-tools/test/distribution/test_cli_deps_resources.py`
- **Depends on**: none (no code); `api-shapes.ttl`'s CRS table and elevation range mirror `utils/geolocation_constants.py`
- **Used by**: `create` (`project.json`); `excel2json` (`properties-only.json`, `resources-only.json`,
  `lists-only.json`); `validate-data` (SHACL shapes, `shacl-cli-image.yml`); `utils` (`data.xsd`, loaded by
  `xml_parsing` for `xmlupload`, `ingest-xmlupload`, `validate-data`, `cli`, `id2iri`, `excel2xml` and
  `xmllib`); `start_stack` (all of `start-stack/`); `tests`
  (`versions.env`, `data.xsd`, `api-shapes.ttl`); `repo-tooling` (`bump_stack_versions.py` writes
  `versions.env`, `publish-release-to-pypi.yml` reads it)
- **Boundary rules**:
    - Read-only at runtime. Single writer per file: a human via PR, with two exceptions. The only writer of
    `versions.env` is `scripts/bump_stack_versions.py` via a bot PR from `bump-stack-versions.yml` (the file
    says "Do not edit by hand"). The only writer of the copy of `schema/` in `src/dsp_tools/resources/schema/`
    at the repository root is `just sync-schema-copy` (`just check-schema-copy` in `lint-code.yml` fails on a
    difference). `start_stack.py` only writes *copies* into the user's `~/.dsp-tools/start-stack`, never
    back into this tree. (enforcement: review)
    - Runtime code (`src/`) loads these files via `importlib.resources` (never a relative `open()` path), as
    required for correct behavior when installed from a wheel. Tests and scripts use repo-relative paths.
    `packages/dsp-tools/test/distribution/test_cli_deps_resources.py` smoke-tests the installed wheel for the `schema/`
    files
    only; nothing checks the loading style or `start-stack/`/`validate_data/`. (enforcement: review)
    - `api-shapes.ttl` must stay equal to `utils/geolocation_constants.py`; `test_api_shapes_geolocation.py`
    asserts this. (enforcement: static-analysis)
    - New schema/shape/template: add the file under the matching subfolder and wire it into the consuming
    module by hand (`start_stack`'s directory copy-loop picks up new plain files automatically; `.j2`
    templates need explicit render logic). (enforcement: review)
- **Durable state**: these files ARE the durable state; no runtime writer (`versions.env` is bot-written, see
  Boundary rules).
- **Fingerprint**: `0397d1715844`

### docs

- **Paths**: `packages/dsp-tools/docs/**`, `docs/adr/**`, `docs/dsp-tools-split/**`, `mkdocs.yml`
- **Purpose**: The mkdocs-served, user-facing documentation site — distinct from the agent-facing
  `CLAUDE.md`/`CONVENTIONS.md`/`REVIEW.md` files, which this component does not include.
  The ADRs are in `docs/adr/` at the repository root, outside the mkdocs `docs_dir`, because ADRs are a
  lightweight, git-native decision log for the whole repository, not a site page. The six ADRs
  (0001–0006) have no index page; `packages/dsp-tools/CONVENTIONS.md` and `REVIEW.md` reference them.
- **Key entities**: mkdocs nav sections — Overview, User Guides, Running a Local Stack, Data Modelling, Data
  for Mass-Upload, Advanced Workflows, Information for developers, Changelog
- **Public interface**: the rendered site's nav tree, defined in `mkdocs.yml`, and its page/anchor URLs on
  docs.dasch.swiss, which xmllib docstrings link to.
- **Local-context kit**: `mkdocs.yml`, `packages/dsp-tools/docs/developers/mkdocs.md`,
  `.github/workflows/check-docs.yml`,
  `scripts/validate_xmllib_docstring_links.py`, `packages/dsp-tools/docs/xmllib-docs/`,
  `packages/dsp-tools/docs/data-model/json-project/`,
  `packages/dsp-tools/docs/developers/architecture/error-handling.md`
- **Depends on**: `xmllib` (mkdocstrings pulls its docstrings for the API reference); `repo-tooling`
  (`packages/dsp-tools/docs/changelog.md` includes `packages/dsp-tools/CHANGELOG.md` via include-markdown)
- **Used by**: developers and agents reading it; `xmllib` (docstrings hard-code page/anchor URLs); a few
  unchecked links from `commands/excel2xml/excel2xml_lib.py` and `commands/update_legal/exceptions.py` (the
  `excel2xml` links point to `/DSP-TOOLS/file-formats/xml-data-file/`, a path that no longer exists); the
  `dasch-swiss/dsp-docs` site. Whether/where to update it on a given change is gated by the `update-docs`
  skill.
- **Boundary rules**:
    - A new page must be added to `mkdocs.yml`'s `nav:` tree by hand — `validation.omitted_files: warn`
    becomes a build-failing error under the `--strict` flag the required `check-docs` CI check runs (see
    `mkdocs.yml`'s own comment above its `validation:` block), so an unregistered page fails CI, it does not
    silently disappear. (enforcement: static-analysis)
    - Renaming or moving a page or heading that an xmllib docstring links to fails
    `just check-xmllib-docstring-links` in `check-docs`. The script scans only `xmllib/`, so links from
    other code are not checked. (enforcement: static-analysis)
    - External http(s) links are checked by lychee on every pull request (`check-external-links.yml`,
    config `lychee.toml`), deliberately not a required check. (enforcement: static-analysis, non-gating)
    - Every Markdown file except `CHANGELOG.md` must pass `just markdownlint` (`.markdownlint.yml`), which
    runs in `just lint` and in the required `check-docs` job; MD060, for example, requires one consistent
    column style per table. (enforcement: static-analysis)
- **Durable state**: none in this repo — the combined site is published from the separate
  `dasch-swiss/dsp-docs` repo, which dsp-tools' release workflow notifies on release.
- **Fingerprint**: `99730cd1e08a`

### tests

- **Paths**: `packages/dsp-tools/test/**`, `packages/dsp-tools/testdata/**`
- **Purpose**: The six-tier test suite (unittests, integration, e2e via testcontainers, legacy_e2e against
  a running stack, distribution against an installed wheel plus `start-stack`, benchmarking) and its
  fixture data.
- **Key entities**: `pytest_sessionstart` (`packages/dsp-tools/test/conftest.py`), `USED_SHORTCODE_SHORTNAMES.md`,
  `systematic-project-4123.json`/`test-data-systematic-4123.xml`, `_get_image_versions`
  (`packages/dsp-tools/test/e2e/setup_testcontainers/setup.py`)
- **Public interface**: none — this component consumes the rest of the map.
- **Local-context kit**: `packages/dsp-tools/test/conftest.py`, the Testing Conventions of `packages/dsp-tools/CONVENTIONS.md`,
  `packages/dsp-tools/testdata/USED_SHORTCODE_SHORTNAMES.md`,
  `packages/dsp-tools/test/e2e/setup_testcontainers/setup.py`
- **Depends on**: every component in this map (it's what's under test), including `repo-tooling`'s
  `scripts/` (`scripts/test/`); testcontainers read image versions from
  `packages/dsp-tools/src/dsp_tools/resources/start-stack/versions.env`; pytest/pytest-xdist/testcontainers and the DSP
  Docker
  images (true-external); the e2e setup needs a running Docker daemon and downloads the Sipi config from
  `raw.githubusercontent.com/dasch-swiss/dsp-api` (network)
- **Used by**: CI — `tests.yml` (unittests and integration via `just`; benchmarking and distribution via
  raw `pytest`), `tests-e2e.yml` (via `just e2e-test-*` and `just legacy-e2e-tests`); developers
- **Boundary rules**:
    - Reaching into private (`_`-prefixed) names is the norm in unit tests (about half of the files, incl.
    the `scripts/` tests) and occurs in integration tests (7 of 22) and in the e2e `validate_data` tests
    (`_validate_data`, 4 of 15 e2e files). Only legacy_e2e stays strictly black-box (CLI-level).
    (enforcement: review)
    - Tests run with `packages/dsp-tools/` as the working directory, because their paths (`testdata/...`)
    are relative to it. `pytest_sessionstart` in `packages/dsp-tools/test/conftest.py` stops a run from
    another directory and names `just dsp-tools-pytest`. (enforcement: static-analysis)
    - E2E three-place wiring: a test dir or file under `packages/dsp-tools/test/e2e/commands/`, a `just e2e-test-<name>`
    recipe, and a matching job in `.github/workflows/tests-e2e.yml` — a test not registered in all three
    silently never runs in CI. (enforcement: docs-only; verified consistent for all six e2e targets)
- **Durable state**: `packages/dsp-tools/testdata/USED_SHORTCODE_SHORTNAMES.md` is a human-maintained register (single
  writer:
  whoever adds a shortcode, reviewed via PR diff); the e2e testcontainers and the distribution tier's
  `start-stack` spin up ephemeral Docker state, discarded after the run. The e2e testcontainers also write
  per-run directories under `packages/dsp-tools/testdata/e2e/` and port lockfiles under
  `packages/dsp-tools/testdata/e2e/testcontainer_port_lockfiles/`
  (single writer: `packages/dsp-tools/test/e2e/setup_testcontainers/`). `get_containers` removes them in a `finally`
  block but
  ignores a `PermissionError`, so leftovers can remain; they are gitignored.
- **Fingerprint**: `a03ac76de102`

### repo-tooling

- **Paths**: `pyproject.toml`, `packages/dsp-tools/pyproject.toml`, `justfile`, `uv.lock`, `.github/**`, `scripts/**`,
  `k6/**`,
  `.pre-commit-config.yaml`, `.editorconfig`, `.gitignore`, `.markdownlint.yml`, `.yamllint.yml`,
  `.yamlfmt.yml`, `.kodus-readiness.yml`, `codecov.yml`, `lychee.toml`, `packages/dsp-tools/CHANGELOG.md`, `LICENSE`,
  `README.md`, `SECURITY.md`, `.env.example`, `.git-blame-ignore-revs`, `packages/dsp-tools/.vulture_whitelist.py`,
  `CLAUDE.md`, `REVIEW.md`, `CONTEXT.md`, `packages/dsp-tools/CONVENTIONS.md`, `packages/dsp-tools/REVIEW.md`,
  `packages/dsp-tools/CONTEXT.md`, `CONVENTIONS.md`, `eng.yaml`, `packages/dsp-tools/src/dsp_tools/__init__.py`,
  `packages/dsp-tools/src/dsp_tools/py.typed`, `packages/dsp-tools/src/dsp_tools/commands/__init__.py`, `.claude/**`,
  `.python-version`, `packages/dsp-tools/CLAUDE.md`
- **Purpose**: Repo-level build, lint, and CI tooling — everything a developer or CI runs that isn't
  application code, docs, or tests — plus repo-level policy, templates and developer config (security
  policy, PR template, `.env.example`, blame-ignore list).
- **Key entities**: `just` recipes (lint, mypy, vulture, unittests, integration-tests, e2e-tests,
  legacy-e2e-tests, vulture-dsp-tools, vulture-vre), release-please, `scripts/bump_version.py`
  (dev-release `.postN`, per package),
  `scripts/bump_stack_versions.py` (start-stack version-bump PR), `scripts/merge_pr_when_green.py` and the
  composite action `.github/actions/merge-pr-when-green` (bot-PR auto-merge), `scripts/vre_lower_bound.py`
  (the only writer of the `dsp-vre` line of dsp-tools: lower bound on the release PR, exact pin in the
  dev release), `.github/actions/setup-from-wheel` (builds and installs both wheels), `readiness.yml`,
  `.github/pull_request_template.md`, `.env.example` (the optional runtime env vars; never loaded by
  DSP-TOOLS itself)
- **Public interface**: the justfile's recipe names, any `.github/workflows/*.yml` (auto-discovered by
  GitHub Actions), and the local composite actions `.github/actions/*/action.yml`.
- **Local-context kit**: `justfile`, `pyproject.toml`, `CLAUDE.md` (dev commands and the index of the
  instruction files), `README.md` (detailed dev setup; no CONTRIBUTING.md exists)
- **Depends on**: ruff, mypy, pytest, vulture, markdownlint-cli, yamllint, yamlfmt, lychee, pre-commit,
  release-please, `gh` CLI (true-external); the dasch-specs `assessments/regression-check` action, fetched
  at `main` by `readiness.yml` (remote-owned); `scripts/validate_xmllib_docstring_links.py` imports
  `dsp_tools.setup.ansi_colors` (the one in-process import); `scripts/bump_stack_versions.py` writes
  `resources/start-stack/versions.env`
- **Used by**: CI, developers running `just <recipe>`, pre-commit git hooks; `tests`
  (`scripts/test/` imports `scripts.*`, incl. private names); `docs` (includes `CHANGELOG.md`);
  GitHub's blame view reads `.git-blame-ignore-revs` (local git only after
  `git config blame.ignoreRevsFile .git-blame-ignore-revs`)
- **Boundary rules**:
    - `.github/workflows/*.yml` is reserved-path/auto-discovered by GitHub Actions; the justfile is one flat
    file with no such convention. CI does not run `just lint`: `lint-code.yml` and `check-docs.yml` call
    each lint recipe one by one. So a new lint recipe is wired by hand in two places: `lint`'s parallel
    dispatcher and a CI workflow. (enforcement: structure for workflows, docs-only for the justfile/CI
    wiring)
    - `k6/` is fully standalone (its own justfile), not referenced from the root justfile or any CI workflow.
    (enforcement: structure)
    - `scripts/bump_stack_versions.py` writes `resources/start-stack/versions.env` through a bot PR
    (`bump-stack-versions.yml`). (enforcement: review)
    - `.env.example` is a hand-kept copy of the env vars that `packages/dsp-tools/src/` reads; nothing checks that the
      two
    stay in sync. (enforcement: review)
    - `.git-blame-ignore-revs` may list only commits that change formatting and nothing else.
    (enforcement: docs-only, its header comment)
- **Durable state**: the `CHANGELOG.md` and the `pyproject.toml` version field of each package in `packages/`,
  and `.github/release-please-manifest.json`, are written by the release-please GitHub Action (one release PR
  per package), not by hand; `.git-blame-ignore-revs` is
  maintained by hand; `scripts/bump_version.py` also rewrites the version to `X.Y.Z.postN`, but only
  inside the CI checkout of `publish-dev-release-to-pypi.yml` (never committed). That workflow publishes a
  dsp-vre dev release first and pins dsp-tools to it (`vre_lower_bound.py pin`). On the `dsp-tools`
  release PR,
  `release-please.yml` also rewrites the `dsp-vre` lower bound in `packages/dsp-tools/pyproject.toml`
  (`scripts/vre_lower_bound.py raise`). `uv.lock` has three
  writers, all through the uv resolver: developers (`uv sync`/`uv add`), `release-please.yml` (`uv lock`
  plus commit), and dependabot.
- **Fingerprint**: `b39d0a461b19`

### dsp-vre

- **Paths**: `packages/dsp-vre/**`
    - exclude: `packages/dsp-vre/src/dsp_vre/clients/**` (the `clients` component)
- **Purpose**: Separate workspace package (PyPI name `dsp-vre`): the Python client library for the DSP-API of
  a DSP server. It holds the input dataclasses and factories of a project, their validation, and the operations
  that write a project to a server. The public modules `vre_*` re-export the names of the internal modules `_*`.
  This entry also holds the package files, docs and tests.
- **Key entities**: `connect()`, `Session`, `create_project()`, `create_or_skip_project()`,
  `set_legal_settings()`, `create_users()`, `create_or_skip_users()`, `create_or_ensure_users()`,
  `create_or_skip_groups()`, `add_or_skip_memberships()`, `set_permission_settings()`, `allowed_operations()`,
  `add_data_model()`, `add_controlled_vocabulary()`, `check_complete_input()`, `ProjectInput`, `ExistingItems`,
  `SummaryResult`, `ProblemDetails`, `ProgressStep`, `ProgressEvent`, `PartOf`
  (`custom_properties()` in `_part_of.py`); in `_core/`: `Result`
  (`Success`, `Failure`), `Report`, `Stopped`,
  `DefectError`, `ExpectationFailedError`, `Step`, `run_steps()`, `call()`;
  in `_create/`: `WriteContext`, `StepTracker` (`models/steps.py`),
  `data_model_items()` (`writes.py`), `ProjectIris`,
  `unsupported_problems()`, `to_result()`; `NullHandler` on the logger `dsp_vre`
- **Public interface**: the `__all__` of the modules `vre_session`, `vre_project`, `vre_permissions`,
  `vre_data_model`, `vre_controlled_vocabularies`, `vre_results` and `vre_texts` (ADR 0001, addendum
  "Import Paths"), and the `validate()` method of each input dataclass. Each other top-level module starts with
  an underscore. It is not released yet. `dsp_vre.clients.__all__` is the interface that dsp-tools uses.
- **Local-context kit**: `CLAUDE.md`, `CONVENTIONS.md`, `docs/developers/adr/0001-public-interface.md`,
  `src/dsp_vre/vre_*/__init__.py`, `src/dsp_vre/_create/writes.py`, `src/dsp_vre/_create/to_parsed.py`,
  `test/unittests/test_public_modules.py`
- **Depends on**: `clients` (`_core/`: the authentication protocol, `exceptions`,
  `request_utils`; `_create/`, `_permissions/` and
  `_server_errors.py`: the project, list, user, ontology and permissions clients, plus
  `exceptions`, `client_warnings`, `request_utils`); true-external: `requests` (`_core/http.py`, and through `clients`),
  `urllib3` (its exceptions), `rdflib`, `regex`,
  `rustworkx` (`packages/dsp-vre/pyproject.toml`). Nothing in dsp-tools. Test-only: pytest,
  `requests-mock`.
- **Used by**: dsp-tools declares it as a dependency (`packages/dsp-tools/pyproject.toml`, source: the uv
  workspace) and imports `clients`. `setup` configures the loggers `dsp_vre` and `dsp_vre.notices` by name.
  `tests`: the e2e test `test_vre_set_up_project.py`, because the testcontainers set-up is in dsp-tools.
- **Boundary rules**:
    - `dsp_vre` never imports `dsp_tools`. (enforcement: static-analysis, ruff `TID251` banned-api in
    `packages/dsp-vre/pyproject.toml`, plus `test_no_dsp_tools_import.py`)
    - dsp-tools imports only `vre_*` and `clients`, never an internal module `dsp_vre._*`. (enforcement:
    static-analysis, ruff `TID251` banned-api in `packages/dsp-tools/pyproject.toml`, one entry for each
    top-level `_*` module; the e2e test `test_vre_set_up_project.py` is exempt, it reads the server state with
    `_create/existing.py`)
    - A public name is in the `__all__` of one `vre_*` module only, and each `vre_*` package holds only its
    `__init__.py`. (enforcement: static-analysis, `test_public_modules.py`)
    - No file formats (JSON project file, XML data file, Excel). Input and output are Python objects.
    (enforcement: docs-only, `packages/dsp-vre/CONVENTIONS.md`)
    - In a domain package, dataclasses and enums are in `models/`, factories in the module above it, operations
    in `operations.py`. (enforcement: docs-only, `packages/dsp-vre/CONVENTIONS.md`)
    - No console output, no prompt, no `sys.exit`: an operation returns a result and reports progress
    through `on_progress`. (enforcement: review)
    - A primitive (`primitives.py` or `primitives/` of a domain) is imported only by an `operations.py` or a
    primitive. `_core/http.py` and `_core/refusals.py` are imported only by the primitives, the login and `_core/`.
    (enforcement: static-analysis, `test_conventions.py`)
    - The engine package `_create/` is imported only by an `operations.py` or a primitive. Its copy of the server code of
    `dsp-tools create` changes only where dsp-vre needs other behaviour, until dsp-tools `create` uses dsp-vre.
    (enforcement: static-analysis, `ENGINE_PACKAGES` in `test_conventions.py`; the copy rule is docs-only)
    - An input feature that the copied server code cannot write gives `NotSupportedYet`, and nothing is
    written (`_create/unsupported.py`). (enforcement: structure)
    - The tests run with `packages/dsp-vre/` as the working directory (`just vre-unittests`). The two
    top-level `test` packages cannot import each other, so shared test helpers are copied.
    (enforcement: structure)
    - Without a handler of the caller, the package writes nothing (`NullHandler`). (enforcement:
    static-analysis, `test_logging_setup.py`)
    - `just vulture-vre` scans the package alone. A name that only dsp-tools or a Protocol uses goes into
    `.vulture_whitelist.py`. (enforcement: static-analysis, `just vulture` in `lint-code.yml`)
- **Durable state**: writes only to the DSP server. Four writers, one for each kind of item. Two of them write
  through the clients: `_create/writes.py` (controlled vocabularies, data models, classes, properties,
  cardinalities, DOAP overrules, in the order of `ProgressStep`) and
  `_create/server/default_permissions.py` (group DOAPs). `set_permission_settings` also writes directly through a client
  (`set_restricted_view`). The other two write with `_core/http.py`, without a client:
  `_project/primitives.py` (the project and its legal settings) and `_permissions/primitives/` (users, groups,
  memberships).
- **Fingerprint**: `a3b2578d3d99`

## Cross-cutting concerns

### error/ (`packages/dsp-tools/src/dsp_tools/error/**`)

Two-branch exception hierarchy: `BaseError` → `UserError` (user can fix it) / `InternalError` (needs a
developer; auto-appends contact info and the log path). `custom_warnings.py` mirrors this for warnings;
`problems.py` defines the `Problem` protocol used by Group B's aggregated-error pattern. `exceptions.py` also
holds `DaschEmployeeAccountUsedForUploadError` (raised by `utils/dsp_user_account_check.py` when the user declines
an upload to a prod-like server with a DaSCH employee account), and `custom_warnings.py` holds
`DspAdminAccountNotInProjectFileWarning` (emitted by `create` when the project file lacks the project admin account).
Per
`packages/dsp-tools/docs/developers/architecture/error-handling.md`: catch only recoverable external failures and let
your own
bugs crash; Group A commands (`create`, `xmlupload`, `get`, …) fail fast, Group B commands (`excel2json`,
`validate-data`, `xmllib`, …) collect every `Problem` into one aggregated `UserError`. Ten command modules
define their own `exceptions.py` subclassing from here (so do `cli/`, `utils/` and `xmllib/internal/`).
`clients` (package `dsp-vre`) has its own parallel hierarchy (`DspVreBaseError` →
`DspVreUserError`/`DspVreInternalError`). `exceptions.py` imports their two base classes and defines
`ANY_DSP_ERROR` and `ANY_USER_ERROR`, which name both roots. Every catch around a client call uses them
(`cli/entry_point.py` for user errors). Imported by 71 files in `src/`, 96 including tests. No durable
state.

- **Fingerprint**: `27f3b4eacb37`

### setup/ (`packages/dsp-tools/src/dsp_tools/setup/**`)

Process-startup wiring, not a component with request-level dependents: `logger_config()` (loguru sinks; it
also passes the records of the standard logger `dsp_vre` to loguru, with the origin of each record, and
prints `dsp_vre.notices` on the terminal; `_replace_handler` keeps one handler of each type) and
`initialize_warnings()` (routes `DspToolsWarning` and `DspVreUnexpectedStatusCodeWarning`
through custom formatting) are each called once, in
`cli/entry_point.py` (and once per session in `packages/dsp-tools/test/conftest.py`'s `pytest_sessionstart`;
`packages/dsp-tools/test/unittests/setup/test_logger_config.py` calls `logger_config()` again and restores the sinks
after each
test). The log sinks write variable values into tracebacks (loguru `diagnose`) only if
`DSP_TOOLS_LOG_VARIABLE_VALUES=true` is set in the `.env`, because the values can contain passwords, tokens
and research data. `dotenv.py` loads a local `.env`; `ansi_colors.py` is terminal color constants. Imported
by 36 files outside `setup/`. Durable state is the one-shot loguru sink registry and the two handlers on
the `dsp_vre` loggers, written once at process start (repeated calls replace the handlers).

- **Fingerprint**: `3ff9ca5d2ed5`

### legacy_models/ (`legacy_models/**` in `packages/dsp-tools/src/dsp_tools/`)

Top-level, distinct from `commands/get/legacy_models/`.

Three shared, effectively-immutable value types: `LangString` (language-tagged string), `DateTimeStamp`
(validated `xsd:dateTimeStamp`), `ProjectContext` (a one-shot snapshot of a project's shortcode/group/user
lookups, built once from server data). Imported by `get`, `excel2xml`, `validate-data`, `xmlupload`, and
`utils`. Still raises `BaseError` directly rather than `UserError`/`InternalError` — a known legacy exemption
per the error-handling doc. No durable state beyond each instance's own value.

- **Fingerprint**: `1d8e659f0b09`

## Conventions

- **Module granularity budget**: local-context kit ≤7 files per component (no component in this repo needed
  more). (enforcement: review)
- **One-way top-level dependency direction** (as designed; violated today in several places — see below):
  `cli` → `commands/*` → `utils`/`xmllib`/`resources` → `error`/`setup`/`legacy_models`, and everything in
  dsp-tools, `error` included → `clients` (package `dsp-vre`), which imports nothing from dsp-tools.
  Nothing below a layer
  should import from above it. Besides the banned constructs below, top-level
  `legacy_models/projectContext.py` imports `clients.connection` and `commands/get/legacy_models`.
  (enforcement: docs-only; no import-linter contract exists)
- **Commands never import from other commands** (stated in `utils/CLAUDE.md` and `packages/dsp-tools/CONVENTIONS.md`;
  enforcement: docs-only; currently violated): `mapping`→`excel2json`, `validate-data`→`create`,
  `validate-data`↔`xmlupload`, `ingest-xmlupload`→`validate-data`. Shared logic belongs in
  `utils/` instead. Accepted exceptions: `ingest-xmlupload`→`xmlupload` (ADR 0006) and
  `resume-xmlupload`→`xmlupload` (it continues an interrupted `xmlupload` with the state that `xmlupload` saved).
- **Wiring convention**: a new CLI command touches three files — `cli/create_parsers.py`,
  `cli/call_action.py`, and either `cli/call_action_files_only.py` or `cli/call_action_with_network.py`
  depending on whether it needs network/Docker access. (enforcement: review)
- **Colocated-doc expectation**: most command directories carry a `CLAUDE.md`; `commands/get/` is the one
  confirmed gap. (enforcement: docs-only)
- **Banned constructs**:

| Pattern | Why it couples globally | Alternative | Enforcement |
| --- | --- | --- | --- |
| A command imports directly from another command's package | Spreads blast radius silently; contradicts the stated rule | Move the shared logic into `utils/` or a new neutral module | docs-only (violated: `mapping`→`excel2json`, `validate-data`→`create`, `validate-data`↔`xmlupload`, `ingest-xmlupload`→`validate-data`; accepted: `ingest-xmlupload`→`xmlupload` (ADR 0006) and `resume-xmlupload`→`xmlupload`) |
| A command imports from `cli/` | Inverts the `cli` → `commands/*` direction; CLI-argument types leak into command code | Define the shared argument type outside `cli/` (for example in `utils/`) and let `cli` build it | docs-only (violated: 14 files import `cli.args`, `mapping/config_file.py` imports `cli.utils` — see the `cli` entry) |
| `utils/` importing from `commands/` | Inverts `utils`' leaf-dependency role; real circular-import risk since every command also imports `utils` | Move the shared type/constant into `utils/` itself | docs-only (violated: 5 files / 9 import sites — see the `utils` entry) |
| `clients/` importing anything from `dsp_tools` | `clients/` is the separate package `dsp-vre`; an import of `dsp_tools` makes the dependency two-way | Define the shared type in `clients/`, or convert at the call site in dsp-tools | static-analysis (ruff `TID251` in `packages/dsp-vre/pyproject.toml`, `test_no_dsp_tools_import.py`; no violations) |
| `xmllib` importing `dsp_tools.error`/`setup`, or `utils` outside shared constants and data-format utilities | ADR 0002 keeps `xmllib` conceptually independent of the rest of dsp-tools | Vendor the helper into `xmllib/internal/`. Shared constants and data-format utilities go in `utils/` and xmllib imports them from there (ADR 0002 exception) | docs-only (violated: 7 files — see the `xmllib` entry) |
