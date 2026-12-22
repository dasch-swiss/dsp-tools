"""Builds the requests that create a project or a custom group."""

from typing import Any

from dsp_vre._serialisation.models.parsed_project import ParsedGroup
from dsp_vre._serialisation.models.parsed_project import ParsedProjectMetadata


def serialise_one_group(group: ParsedGroup, project_iri: str) -> dict[str, Any]:
    return {
        "name": group.name,
        "descriptions": [{"value": desc.text, "language": desc.lang} for desc in group.descriptions],
        "project": project_iri,
        "status": True,
        "selfjoin": False,
    }


def serialise_project(project: ParsedProjectMetadata) -> dict[str, Any]:
    descriptions = [{"value": value, "language": lang} for lang, value in project.descriptions.items()]
    info = {
        "shortcode": project.shortcode,
        "shortname": project.shortname,
        "longname": project.longname,
        "description": descriptions,
        "keywords": project.keywords,
        "status": True,
        "selfjoin": False,
    }
    if project.enabled_licenses:
        info["enabledLicenses"] = project.enabled_licenses
    return info
