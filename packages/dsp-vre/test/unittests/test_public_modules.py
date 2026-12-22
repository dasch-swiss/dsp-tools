"""The public modules of ADR 0001, addendum "Import Paths"."""

import importlib
from collections import Counter
from pathlib import Path

import pytest

PACKAGE = Path("src/dsp_vre")

CLASS_FACTORIES = [
    f"{kind}_class" for kind in ("audio", "compressed_archive", "document", "image", "plain", "text", "video")
]
PROPERTY_FACTORIES = [
    f"{kind}_property"
    for kind in (
        "boolean",
        "color",
        "comment",
        "controlled_vocabulary",
        "date",
        "decimal",
        "geolocation",
        "geoname",
        "integer",
        "link",
        "link_to_class_with_file",
        "region_preview",
        "text_formatted",
        "text_multi_line",
        "text_one_line",
        "time",
        "uri",
        "is_part_of",
        "seqnum",
    )
]
CARDINALITY_FACTORIES = [f"{kind}_cardinality" for kind in ("zero_or_one", "one", "zero_or_more", "one_or_more")]
CLASS_TYPES = [f"{kind}Class" for kind in ("Audio", "CompressedArchive", "Document", "Image", "Plain", "Text", "Video")]
PROPERTY_TYPES = [
    f"{kind}Property"
    for kind in (
        "Boolean",
        "Color",
        "Comment",
        "ControlledVocabulary",
        "Date",
        "Decimal",
        "Geolocation",
        "Geoname",
        "Integer",
        "Link",
        "LinkToClassWithFile",
        "RegionPreview",
        "TextFormatted",
        "TextMultiLine",
        "TextOneLine",
        "Time",
        "Uri",
        "IsPartOf",
        "Seqnum",
    )
]
CONTEXTS = [
    "Context",
    "ServerContext",
    "ProjectContext",
    "LegalSetting",
    "LegalSettingsContext",
    "PermissionSetting",
    "PermissionSettingsContext",
    "UserContext",
    "GroupContext",
    "MembershipContext",
    "ProjectAdminContext",
    "GroupMembershipContext",
    "DataModelContext",
    "CardinalityContext",
    "VisibilityContext",
    "FileVisibilityContext",
    "ControlledVocabularyContext",
    "NodeContext",
]
RESULTS = [
    "Result",
    "Success",
    "Failure",
    "Problem",
    "Done",
    "Created",
    "Written",
    "Existing",
    "Report",
    "Entry",
    "Progress",
]
PROBLEMS = [
    "AlreadyExists",
    "BadCredentials",
    "Conflict",
    "InvalidInput",
    "MissingRight",
    "RequiredRole",
    "NotAttempted",
    "NotFound",
    "OutcomeUnknown",
    "Rejected",
    "Stopped",
    "UserMismatch",
    "VisibilityMismatch",
]
EXCEPTIONS = [
    "ExpectationFailedError",
    *(f"{kind}Error" for kind in PROBLEMS if kind not in {"RequiredRole", "Stopped"}),
    "DefectError",
    "ConnectionLostError",
    "NotLoggedInError",
    "ServerError",
    "InternalError",
    "UnexpectedStatusError",
    "MalformedAnswerError",
    "UnsupportedDataError",
]
PROBLEM_TYPES = [
    "ServerUnreachable",
    "RejectedByServer",
    "OperationNotAllowed",
    "UnsupportedByServer",
    "ProjectNotFound",
    "NotSupportedYet",
    "CircularInheritance",
    "DuplicateName",
    "UnresolvedReference",
    "MissingLanguage",
    "EmptyText",
    "InvalidFormat",
    "EmptyValue",
    "MissingValue",
    "InvalidShortcode",
    "DataLicenseNotCreativeCommons",
    "InvalidRestrictedView",
    "FileVisibilityOnPrivateClass",
    "DuplicateCardinality",
    "LimitedViewNotAllowed",
    "IsPartOfWithSeveralTargets",
    "PartOfPropertyInCardinalities",
    "PartOfTargetNotPlain",
    "LinkTargetWithoutFile",
]

EXPECTED_NAMES = {
    "vre_session": ["connect", "Session"],
    "vre_project": [
        "create_project",
        "create_or_skip_project",
        "set_legal_settings",
        "project",
        "legal_settings",
        "Project",
        "ProjectLegalSettings",
        "ProjectProblem",
        "License",
    ],
    "vre_permissions": [
        "create_users",
        "create_or_skip_users",
        "create_or_ensure_users",
        "create_or_skip_groups",
        "add_or_skip_memberships",
        "set_permission_settings",
        "allowed_operations",
        "user_account",
        "user",
        "group",
        "membership",
        "permission_settings",
        "restricted_percent",
        "restricted_square",
        "watermark",
        "UserProblem",
        "GroupProblem",
        "MembershipProblem",
        "PermissionSettingsProblem",
        "User",
        "UserAccount",
        "Group",
        "ProjectRole",
        "ProjectMembership",
        "ProjectPermissionSettings",
        "RestrictedPercent",
        "RestrictedSquare",
        "Watermark",
        "RestrictedView",
        "Operation",
        "Visibility",
        "FileVisibility",
    ],
    "vre_data_model": [
        "create_or_skip_data_model",
        "data_model",
        "names",
        "class_name",
        "property_name",
        "controlled_vocabulary_ref",
        "external_iri",
        "part_of",
        *CLASS_FACTORIES,
        *PROPERTY_FACTORIES,
        *CARDINALITY_FACTORIES,
        "DataModel",
        "DataModelNames",
        "DataModelProblem",
        "ClassName",
        "PropertyName",
        "ControlledVocabularyRef",
        "ExternalIri",
        "PartOf",
        "ResourceClass",
        "Property",
        "Cardinality",
        "CardinalityNumber",
        *CLASS_TYPES,
        *PROPERTY_TYPES,
    ],
    "vre_controlled_vocabularies": [
        "controlled_vocabulary",
        "node",
        "ControlledVocabulary",
        "ControlledVocabularyNode",
        "ControlledVocabularyProblem",
        "create_or_skip_controlled_vocabularies",
    ],
    "vre_results": [
        *RESULTS,
        *PROBLEMS,
        *EXCEPTIONS,
        "SummaryResult",
        "SummarySuccess",
        "PartialSuccess",
        "SummaryFailure",
        "CreatedItem",
        "SkippedItem",
        "ProgressEvent",
        "ProgressStep",
        "StepStarted",
        "ItemDone",
        "StepFinished",
        "ProblemDetails",
        "ProblemType",
        "sort_problems",
        *CONTEXTS,
        *PROBLEM_TYPES,
    ],
    "vre_texts": ["Language", "Label", "Comment", "Description", "label", "comment", "description"],
}


def test_top_level_holds_only_public_clients_and_internal_modules() -> None:
    offenders = [
        path.name
        for path in PACKAGE.iterdir()
        if path.name not in {"__init__.py", "py.typed", "clients", "__pycache__"}
        and not path.name.startswith(("vre_", "_"))
    ]
    assert offenders == []


def test_the_public_modules_are_the_expected_ones() -> None:
    public = sorted(path.name for path in PACKAGE.iterdir() if path.name.startswith("vre_"))
    assert public == sorted(EXPECTED_NAMES)


@pytest.mark.parametrize("module", sorted(EXPECTED_NAMES))
def test_a_public_module_holds_only_its_init(module: str) -> None:
    files = sorted(path.name for path in (PACKAGE / module).iterdir() if path.name != "__pycache__")
    assert files == ["__init__.py"]


@pytest.mark.parametrize(("module", "names"), sorted(EXPECTED_NAMES.items()))
def test_a_public_module_exports_the_expected_names(module: str, names: list[str]) -> None:
    imported = importlib.import_module(f"dsp_vre.{module}")
    assert sorted(imported.__all__) == sorted(names)
    assert [name for name in imported.__all__ if not hasattr(imported, name)] == []


def test_a_name_is_public_in_one_module_only() -> None:
    counts = Counter(name for names in EXPECTED_NAMES.values() for name in names)
    assert [name for name, count in counts.items() if count > 1] == []
