"""Conversions of the IRIs of DSP ontologies."""

import regex

from dsp_vre._constants import KNORA_API_NAME
from dsp_vre._constants import KNORA_API_PREFIX

_PROJECT_ONTOLOGY = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2$")
_PROJECT_IRI = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2#(.+)$")
_INTERNAL_IRI = regex.compile(r"^http://www\.knora\.org/ontology/(?:[0-9A-F]{4}/)?([^/#]+)#(.+)$")
_INTERNAL_BASE = "knora-base"


def data_model_of_ontology(ontology_iri: str) -> str:
    """The name of the data model of a project ontology, or an empty string for another ontology."""
    found = _PROJECT_ONTOLOGY.search(ontology_iri)
    return found.group(1) if found else ""


def split_project_iri(iri: str) -> tuple[str, str] | None:
    """The data model and the name of a class or a property of a project ontology. `None` for another IRI."""
    found = _PROJECT_IRI.search(iri)
    return (found.group(1), found.group(2)) if found else None


def split_known_iri(iri: str) -> tuple[str, str] | None:
    """The same as `split_project_iri`, and also `knora-api` and the name for a built-in class or property."""
    if iri.startswith(KNORA_API_PREFIX):
        return KNORA_API_NAME, iri.removeprefix(KNORA_API_PREFIX)
    return split_project_iri(iri)


def split_internal_iri(iri: str) -> tuple[str, str] | None:
    """The same as `split_known_iri`, for the form of the IRIs in the answers of the permission routes."""
    found = _INTERNAL_IRI.search(iri)
    if not found:
        return None
    data_model, name = found.group(1), found.group(2)
    return KNORA_API_NAME if data_model == _INTERNAL_BASE else data_model, name


def from_dsp_iri_to_prefixed_iri(iri: str) -> str:
    dsp_iri_re = r".+\/(.+?)\/v2#(.+)$"
    if not (found := regex.search(dsp_iri_re, iri)):
        return iri
    return f"{found.group(1)}:{found.group(2)}".rstrip(">")


def make_dsp_ontology_prefix(api_url: str, shortcode: str, onto_name: str) -> str:
    api_fixed = convert_api_url_for_correct_iri_namespace_construction(api_url)
    return f"{api_fixed}/ontology/{shortcode}/{onto_name}/v2#"


def convert_api_url_for_correct_iri_namespace_construction(api_url: str) -> str:
    return regex.sub(r"^https", "http", api_url)
