from unittest.mock import Mock
from unittest.mock import patch

from dsp_vre._create.existing import parse_ontologies
from dsp_vre._create.existing import read_data_models
from dsp_vre._create.existing import read_project_iri
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName
from dsp_vre._models.problem_types import ProjectNotFound
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.session import Session
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import ProjectNotFoundError
from dsp_vre.clients.exceptions import ProjectOntologyNotFoundError

PROJECT_IRI = "http://rdfh.ch/projects/0854"

PREFIXES = """
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix knora-api: <http://api.knora.org/ontology/knora-api/v2#> .
@prefix biblio: <http://localhost:3333/ontology/0854/biblio/v2#> .
"""

BIBLIO = (
    PREFIXES
    + """
<http://localhost:3333/ontology/0854/biblio/v2> a owl:Ontology .
biblio:Book a owl:Class ; rdfs:subClassOf knora-api:Resource, [ a owl:Restriction ] .
biblio:Page a owl:Class ; rdfs:subClassOf knora-api:StillImageRepresentation .
biblio:Scan a owl:Class ; rdfs:subClassOf biblio:Page .
biblio:Novel a owl:Class ; rdfs:subClassOf biblio:Book .
biblio:title a owl:ObjectProperty ; knora-api:objectType knora-api:TextValue .
biblio:hasAuthor a owl:ObjectProperty .
knora-api:Resource a owl:Class .
"""
)

EMPTY = PREFIXES.replace("biblio", "empty") + "<http://localhost:3333/ontology/0854/empty/v2> a owl:Ontology .\n"


def test_parse_ontologies_finds_data_models_classes_and_properties() -> None:
    items = parse_ontologies([BIBLIO, EMPTY])
    assert items.data_models == frozenset({"biblio", "empty"})
    assert items.plain_classes == frozenset(
        {ClassName(data_model="biblio", name="Book"), ClassName(data_model="biblio", name="Novel")}
    )
    assert items.classes_with_file == frozenset(
        {ClassName(data_model="biblio", name="Page"), ClassName(data_model="biblio", name="Scan")}
    )
    assert items.properties == frozenset(
        {PropertyName(data_model="biblio", name="title"), PropertyName(data_model="biblio", name="hasAuthor")}
    )


def test_parse_no_ontologies() -> None:
    items = parse_ontologies([])
    assert items.data_models == frozenset()
    assert items.plain_classes == frozenset()


def _session() -> Session:
    return Session(server="http://localhost:3333", authentication=Mock())


@patch("dsp_vre._create.existing.ProjectClientLive")
def test_project_iri(mock_project: Mock) -> None:
    mock_project.return_value.get_project_iri.return_value = PROJECT_IRI
    assert read_project_iri(_session(), "0854") == PROJECT_IRI


@patch("dsp_vre._create.existing.ProjectClientLive")
def test_project_iri_of_a_project_that_does_not_exist_is_a_failure(mock_project: Mock) -> None:
    mock_project.return_value.get_project_iri.side_effect = ProjectNotFoundError("0854")
    assert read_project_iri(_session(), "0854") == SummaryFailure(
        problems=(ProblemDetails(detail=ProjectNotFound(), context=ProjectContext(shortcode="0854")),)
    )


@patch("dsp_vre._create.existing.ProjectClientLive")
def test_project_iri_with_a_server_error_is_a_failure(mock_project: Mock) -> None:
    mock_project.return_value.get_project_iri.side_effect = DspApiRequestError("down")
    assert isinstance(read_project_iri(_session(), "0854"), SummaryFailure)


@patch("dsp_vre._create.existing.ListGetClientLive")
@patch("dsp_vre._create.existing.OntologyGetClientLive")
def test_read_data_models_with_the_controlled_vocabularies(mock_ontologies: Mock, mock_lists: Mock) -> None:
    mock_ontologies.return_value.get_ontologies.return_value = ([BIBLIO], [])
    mock_lists.return_value.get_all_list_iris_and_names.return_value = {"colours": "colours-iri"}
    result = read_data_models(_session(), "0854")
    assert result.data_models == frozenset({"biblio"})
    assert result.controlled_vocabularies == frozenset({"colours"})


@patch("dsp_vre._create.existing.ListGetClientLive")
@patch("dsp_vre._create.existing.OntologyGetClientLive")
def test_read_data_models_of_a_project_without_data_models(mock_ontologies: Mock, mock_lists: Mock) -> None:
    mock_ontologies.return_value.get_ontologies.side_effect = ProjectOntologyNotFoundError("0854")
    mock_lists.return_value.get_all_list_iris_and_names.return_value = {}
    assert read_data_models(_session(), "0854") == ExistingItems()
