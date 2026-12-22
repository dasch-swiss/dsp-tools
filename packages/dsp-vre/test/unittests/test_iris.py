from dsp_vre._iris import data_model_of_ontology
from dsp_vre._iris import split_internal_iri
from dsp_vre._iris import split_known_iri
from dsp_vre._iris import split_project_iri

SERVER = "http://localhost:3333"


def test_data_model_of_ontology() -> None:
    assert data_model_of_ontology(f"{SERVER}/ontology/0854/biblio/v2") == "biblio"


def test_data_model_of_ontology_without_a_project_ontology() -> None:
    assert data_model_of_ontology("http://api.knora.org/ontology/knora-api/v2") == ""


def test_split_project_iri() -> None:
    assert split_project_iri(f"{SERVER}/ontology/0854/biblio/v2#Book") == ("biblio", "Book")


def test_split_project_iri_of_knora_api() -> None:
    assert split_project_iri("http://api.knora.org/ontology/knora-api/v2#Resource") is None


def test_split_known_iri_also_names_the_built_in_items() -> None:
    assert split_known_iri("http://api.knora.org/ontology/knora-api/v2#seqnum") == ("knora-api", "seqnum")
    assert split_known_iri(f"{SERVER}/ontology/0854/biblio/v2#Book") == ("biblio", "Book")
    assert split_known_iri("http://example.com/title") is None


def test_split_internal_iri() -> None:
    assert split_internal_iri("http://www.knora.org/ontology/0854/biblio#Book") == ("biblio", "Book")
    file_value = "http://www.knora.org/ontology/knora-base#hasStillImageFileValue"
    assert split_internal_iri(file_value) == ("knora-api", "hasStillImageFileValue")
    assert split_internal_iri(f"{SERVER}/ontology/0854/biblio/v2#Book") is None
