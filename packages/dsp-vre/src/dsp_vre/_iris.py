"""Conversions of the IRIs of DSP ontologies."""

import regex

_PROJECT_ONTOLOGY = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2$")
_PROJECT_IRI = regex.compile(r"/ontology/[0-9A-F]{4}/([^/]+)/v2#(.+)$")


def data_model_of_ontology(ontology_iri: str) -> str:
    """The name of the data model of a project ontology, or an empty string for another ontology."""
    found = _PROJECT_ONTOLOGY.search(ontology_iri)
    return found.group(1) if found else ""


def split_project_iri(iri: str) -> tuple[str, str] | None:
    """The data model and the name of a class or a property of a project ontology. `None` for another IRI."""
    found = _PROJECT_IRI.search(iri)
    return (found.group(1), found.group(2)) if found else None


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
