from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ParsedProjectMetadata:
    shortcode: str
    shortname: str
    longname: str
    descriptions: dict[str, str]
    keywords: list[str]
    enabled_licenses: list[str]


@dataclass
class ParsedGroup:
    name: str
    descriptions: list[ParsedGroupDescription]


@dataclass
class ParsedGroupDescription:
    lang: str
    text: str
