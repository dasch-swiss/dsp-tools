from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from enum import Enum
from enum import auto

from dsp_tools.commands.create.models.parsed_ontology import ParsedOntology


@dataclass
class ParsedProject:
    prefixes: dict[str, str]
    project_metadata: ParsedProjectMetadata
    permissions: ParsedPermissions
    groups: list[ParsedGroup]
    users: list[ParsedUser]
    user_memberships: list[ParsedUserMemberShipInfo]
    lists: list[ParsedList]
    ontologies: list[ParsedOntology]


@dataclass
class ParsedProjectMetadata:
    shortcode: str
    shortname: str
    longname: str
    descriptions: dict[str, str]
    keywords: list[str]
    enabled_licenses: list[str]
    data_license: str | None
    data_copyright_holder: str | None
    default_data_authorship: list[str]


class DefaultPermissions(Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class GlobalLimitedViewPermission(Enum):
    ALL = auto()
    NONE = auto()


@dataclass
class LimitedViewPermissionsSelection:
    limited_selection: list[str]


@dataclass
class LimitedViewClasses:
    still_image: set[str]
    moving_image: set[str]
    audio: set[str]


@dataclass
class ParsedPermissions:
    default_permissions: DefaultPermissions
    overrule_private: list[str] | None
    overrule_limited_view: LimitedViewPermissionsSelection | LimitedViewClasses | GlobalLimitedViewPermission
    hide_data_on_test: bool = False
    # the file value property of each private class with a file: Sipi uses only the permissions of the file value
    private_file_values: dict[str, str] = field(default_factory=dict)


@dataclass
class ParsedGroup:
    name: str
    descriptions: list[ParsedGroupDescription]


@dataclass
class ParsedGroupDescription:
    lang: str
    text: str


@dataclass
class ParsedUser:
    username: str
    email: str
    given_name: str
    family_name: str
    password: str
    lang: str


@dataclass
class ParsedUserMemberShipInfo:
    username: str
    is_admin: bool
    groups: list[str]


@dataclass
class ParsedList:
    list_info: ParsedNodeInfo
    children: list[ParsedListNode]


@dataclass
class ParsedNodeInfo:
    name: str
    labels: dict[str, str]
    comments: dict[str, str] | None


@dataclass
class ParsedListNode:
    node_info: ParsedNodeInfo
    children: list[ParsedListNode]
