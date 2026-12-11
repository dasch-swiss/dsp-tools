from dsp_vre._create._iris import data_model_of_ontology
from dsp_vre._create._iris import split_project_iri

SERVER = "http://0.0.0.0:3333"


def test_data_model_of_ontology() -> None:
    assert data_model_of_ontology(f"{SERVER}/ontology/0854/biblio/v2") == "biblio"


def test_data_model_of_ontology_without_a_project_ontology() -> None:
    assert data_model_of_ontology("http://api.knora.org/ontology/knora-api/v2") == ""


def test_split_project_iri() -> None:
    assert split_project_iri(f"{SERVER}/ontology/0854/biblio/v2#Book") == ("biblio", "Book")


def test_split_project_iri_of_knora_api() -> None:
    assert split_project_iri("http://api.knora.org/ontology/knora-api/v2#Resource") is None
