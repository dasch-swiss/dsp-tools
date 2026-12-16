import pytest
from pyoxigraph import RdfFormat
from pyoxigraph import Store
from rdflib import RDF
from rdflib import RDFS
from rdflib import SH
from rdflib import XSD
from rdflib import BNode
from rdflib import Graph
from rdflib import Literal
from rdflib import URIRef

from dsp_tools.commands.validate_data.models.validation import TripleStores
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_0_1_cardinality
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_0_n_cardinality
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_1_cardinality
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_1_n_cardinality
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_all_cardinalities
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import _construct_resource_nodeshape
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import construct_cardinality_node_shapes
from dsp_tools.commands.validate_data.sparql.cardinality_shacl import get_list_of_potentially_problematic_cardinalities
from dsp_tools.utils.rdf_constants import API_SHAPES
from dsp_tools.utils.rdf_constants import DASH
from dsp_tools.utils.rdf_constants import KNORA_API
from test.unittests.commands.validate_data.constants import ONTO
from test.unittests.commands.validate_data.constants import PREFIXES


class TestCheckTripleNumbersOnto:
    def test_nodeshape(self, onto_for_cardinality: Graph) -> None:
        target = Graph(store="Oxigraph")
        _construct_resource_nodeshape(target, onto_for_cardinality)
        number_of_resource_classes = 12
        triples_cls_nodeshape = 16 * number_of_resource_classes
        assert len(target) == triples_cls_nodeshape

    def test_one_nodeshape(self) -> None:
        onto = f"""{PREFIXES}
        onto:TestClass a owl:Class ;
            knora-api:canBeInstantiated true ;
            knora-api:isResourceClass true .
        """
        onto_g = Graph()
        onto_g.parse(data=onto)
        result = Graph(store="Oxigraph")
        _construct_resource_nodeshape(result, onto_g)
        test_cls = ONTO.TestClass
        assert next(result.objects(test_cls, RDF.type)) == SH.NodeShape
        assert next(result.objects(test_cls, DASH.closedByTypes)) == Literal(True)
        properties = list(result.objects(test_cls, SH.property))
        assert len(properties) == 4
        assert next(result.subjects(SH.property, API_SHAPES.hasPermissions_Cardinality)) == test_cls
        label_shape = next(result.subjects(SH.path, RDFS.label))
        assert next(result.subjects(SH.property, label_shape)) == test_cls
        assert next(result.objects(label_shape, RDF.type)) == SH.PropertyShape
        assert next(result.objects(label_shape, SH.minCount)) == Literal(1)
        assert next(result.objects(label_shape, SH.maxCount)) == Literal(1)
        assert next(result.objects(label_shape, SH.severity)) == SH.Violation
        assert next(result.objects(label_shape, SH.message)) == Literal("A label is required", datatype=XSD.string)
        standoff_shapes = next(result.subjects(SH.path, KNORA_API.hasStandoffLinkTo))
        assert next(result.subjects(SH.property, standoff_shapes)) == test_cls
        assert next(result.objects(standoff_shapes, RDF.type)) == SH.PropertyShape
        authorship_shape = next(result.subjects(SH.path, KNORA_API.hasResourceAuthorship))
        assert next(result.subjects(SH.property, authorship_shape)) == test_cls
        assert next(result.objects(authorship_shape, RDF.type)) == SH.PropertyShape

    def test_cardinality_1(self, onto_for_cardinality: Graph) -> None:
        target = Graph(store="Oxigraph")
        _construct_1_cardinality(target, onto_for_cardinality)
        number_of_occurrences_in_onto = 2
        triples_card_1 = 7 * number_of_occurrences_in_onto
        assert len(target) == triples_card_1

    def test_cardinality_0_1(self, onto_for_cardinality: Graph) -> None:
        target = Graph(store="Oxigraph")
        _construct_0_1_cardinality(target, onto_for_cardinality)
        number_of_occurrences_in_onto = 5
        triples_card_0_1 = 7 * number_of_occurrences_in_onto
        assert len(target) == triples_card_0_1

    def test_cardinality_0_n(self, onto_for_cardinality: Graph) -> None:
        target = Graph(store="Oxigraph")
        _construct_0_n_cardinality(target, onto_for_cardinality)
        number_of_occurrences_in_onto = 22  # Inheritance included
        triples_card_0_n = 3 * number_of_occurrences_in_onto
        assert len(target) == triples_card_0_n

    def test_cardinality_1_n(self, onto_for_cardinality: Graph) -> None:
        target = Graph(store="Oxigraph")
        _construct_1_n_cardinality(target, onto_for_cardinality)
        number_of_occurrences_in_onto = 1
        triples_card_1_n = 6 * number_of_occurrences_in_onto
        assert len(target) == triples_card_1_n


def test_construct_cardinality_node_shapes(onto_for_cardinality: Graph) -> None:
    result = construct_cardinality_node_shapes(onto_for_cardinality)
    expected_classes = {
        ONTO.ClassInheritedCardinality,
        ONTO.ClassMixedCard,
        ONTO.CardOneResource,
        ONTO.ClassWithEverything,
        ONTO.TestStillImageRepresentation,
        ONTO.ClassInheritedCardinalityOverwriting,
        ONTO.TestArchiveRepresentation,
        ONTO.TestAudioRepresentation,
        ONTO.TestDocumentRepresentation,
        ONTO.TestMovingImageRepresentation,
        ONTO.TestStillImageRepresentation,
        ONTO.TestTextRepresentation,
        URIRef("http://localhost:3333/ontology/9999/second-onto/v2#SecondOntoClass"),
    }
    result_classes = set(result.subjects(DASH.closedByTypes, Literal(True)))
    assert result_classes == expected_classes


def test_construct_resource_nodeshape_one_res(one_res_one_prop: Graph) -> None:
    result = Graph(store="Oxigraph")
    _construct_resource_nodeshape(result, one_res_one_prop)
    subjects = {iri for x in result.triples((None, None, None)) if not isinstance(iri := x[0], BNode)}
    assert len(subjects) == 1
    subject_iri = subjects.pop()
    assert subject_iri == ONTO.CardOneResource
    node_triples = list(result.triples((subject_iri, None, None)))
    num_triples = 6
    assert len(node_triples) == num_triples
    assert next(result.subjects(RDF.type, SH.NodeShape)) == subject_iri
    assert next(result.objects(subject_iri, DASH.closedByTypes)) == Literal(True)
    assert next(result.subjects(SH.property, API_SHAPES.hasPermissions_Cardinality)) == subject_iri
    label_shape = next(result.subjects(SH.path, RDFS.label))
    assert isinstance(label_shape, BNode)
    assert next(result.subjects(SH.property, label_shape)) == subject_iri
    standoff_shape = next(result.subjects(SH.path, KNORA_API.hasStandoffLinkTo))
    assert isinstance(standoff_shape, BNode)
    assert next(result.subjects(SH.property, standoff_shape)) == subject_iri
    authorship_shape = next(result.subjects(SH.path, KNORA_API.hasResourceAuthorship))
    assert isinstance(authorship_shape, BNode)
    assert next(result.subjects(SH.property, authorship_shape)) == subject_iri


def test_construct_resource_nodeshape_no_res(one_bool_prop: Graph) -> None:
    result = Graph(store="Oxigraph")
    _construct_resource_nodeshape(result, one_bool_prop)
    assert len(result) == 0


class Test1:
    def test_good(self, card_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_cardinality(result, card_1)
        assert len(result) == 7
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert str(next(result.objects(bn, SH.minCount))) == "1"
        assert str(next(result.objects(bn, SH.maxCount))) == "1"
        assert next(result.objects(bn, SH.path)) == ONTO.testBoolean
        assert next(result.objects(bn, SH.severity)) == SH.Violation
        assert str(next(result.objects(bn, SH.message))) == "Cardinality 1"

    def test_good_link_value(self, link_prop_card_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_cardinality(result, link_prop_card_1)
        assert len(result) == 7
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert str(next(result.objects(bn, SH.minCount))) == "1"
        assert str(next(result.objects(bn, SH.maxCount))) == "1"
        assert next(result.objects(bn, SH.path)) == ONTO.testHasLinkToCardOneResource
        assert next(result.objects(bn, SH.severity)) == SH.Violation
        assert str(next(result.objects(bn, SH.message))) == "Cardinality 1"

    def test_empty_0_1(self, card_0_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_cardinality(result, card_0_1)
        assert len(result) == 0

    def test_empty_1_n(self, card_1_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_cardinality(result, card_1_n)
        assert len(result) == 0

    def test_empty_0_n(self, card_0_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_cardinality(result, card_0_n)
        assert len(result) == 0


class Test01:
    def test_good(self, card_0_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_1_cardinality(result, card_0_1)
        assert len(result) == 7
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert str(next(result.objects(bn, SH.minCount))) == "0"
        assert str(next(result.objects(bn, SH.maxCount))) == "1"
        assert next(result.objects(bn, SH.path)) == ONTO.testDecimalSimpleText
        assert next(result.objects(bn, SH.severity)) == SH.Violation
        assert str(next(result.objects(bn, SH.message))) == "Cardinality 0-1"

    def test_good_link_value(self, link_prop_card_01: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_1_cardinality(result, link_prop_card_01)
        assert len(result) == 7
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert str(next(result.objects(bn, SH.minCount))) == "0"
        assert str(next(result.objects(bn, SH.maxCount))) == "1"
        assert next(result.objects(bn, SH.path)) == ONTO.testHasLinkToCardOneResource
        assert next(result.objects(bn, SH.severity)) == SH.Violation
        assert str(next(result.objects(bn, SH.message))) == "Cardinality 0-1"

    def test_empty_1(self, card_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_1_cardinality(result, card_1)
        assert len(result) == 0

    def test_empty_1_n(self, card_1_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_1_cardinality(result, card_1_n)
        assert len(result) == 0

    def test_empty_0_n(self, card_0_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_1_cardinality(result, card_0_n)
        assert len(result) == 0


class Test1N:
    def test_good(self, card_1_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_n_cardinality(result, card_1_n)
        assert len(result) == 6
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert str(next(result.objects(bn, SH.minCount))) == "1"
        assert next(result.objects(bn, SH.path)) == ONTO.testGeoname
        assert next(result.objects(bn, SH.severity)) == SH.Violation
        assert str(next(result.objects(bn, SH.message))) == "Cardinality 1-n"

    def test_empty_1(self, card_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_n_cardinality(result, card_1)
        assert len(result) == 0

    def test_empty_1_n(self, card_0_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_n_cardinality(result, card_0_1)
        assert len(result) == 0

    def test_empty_0_n(self, card_0_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_1_n_cardinality(result, card_0_n)
        assert len(result) == 0


class Test0N:
    def test_good(self, card_0_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_n_cardinality(result, card_0_n)
        assert len(result) == 3
        bn = next(result.subjects(RDF.type, SH.PropertyShape))
        shape_iri = next(result.subjects(SH.property, bn))
        assert shape_iri == ONTO.ClassMixedCard
        assert next(result.objects(bn, SH.path)) == ONTO.testSimpleText

    def test_empty_1_n(self, card_1_n: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_n_cardinality(result, card_1_n)
        assert len(result) == 0

    def test_empty_1(self, card_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_n_cardinality(result, card_1)
        assert len(result) == 0

    def test_empty_0_1(self, card_0_1: Graph) -> None:
        result = Graph(store="Oxigraph")
        _construct_0_n_cardinality(result, card_0_1)
        assert len(result) == 0


def test_construct_all_cardinalities(one_res_one_prop: Graph) -> None:
    result = Graph(store="Oxigraph")
    _construct_all_cardinalities(result, one_res_one_prop)
    assert len(result) == 7
    bn = next(result.subjects(RDF.type, SH.PropertyShape))
    shape_iri = next(result.subjects(SH.property, bn))
    assert shape_iri == ONTO.CardOneResource
    assert str(next(result.objects(bn, SH.minCount))) == "1"
    assert str(next(result.objects(bn, SH.maxCount))) == "1"
    assert next(result.objects(bn, SH.path)) == ONTO.testBoolean
    assert next(result.objects(bn, SH.severity)) == SH.Violation
    assert str(next(result.objects(bn, SH.message))) == "Cardinality 1"


class TestIdentifyPossibleMandatoryCircle:
    def test_representation_with_min(self, knora_store):
        onto_str = f"""{PREFIXES}
    <http://localhost:3333/ontology/9999/in-built/v2#testHasRepresentation> a owl:ObjectProperty ;
        rdfs:label "Target is any Representation" ;
        knora-api:isEditable true ;
        knora-api:isLinkProperty true ;
        knora-api:isResourceProperty true ;
        knora-api:objectType knora-api:Representation ;
        salsah-gui:guiElement salsah-gui:Searchbox ;
        rdfs:subPropertyOf knora-api:hasRepresentation .
        
    <http://localhost:3333/ontology/9999/in-built/v2#TestNormalResource> a owl:Class ;
        rdfs:label "Resource" ;
        knora-api:canBeInstantiated true ;
        knora-api:isResourceClass true ;
        rdfs:subClassOf        
         [ a owl:Restriction ;
            owl:minCardinality 1 ;
            owl:onProperty <http://localhost:3333/ontology/9999/in-built/v2#testHasRepresentation> ] .
        """
        onto_store = Store()
        onto_store.load(onto_str, format=RdfFormat.TURTLE)
        result = get_list_of_potentially_problematic_cardinalities(TripleStores(onto_store, knora_store))
        assert len(result) == 1
        assert result[0].subject == "in-built:TestNormalResource"
        assert result[0].prop == "in-built:testHasRepresentation"
        assert result[0].object_cls == "knora-api:Representation"
        assert result[0].card == "1-n"

    def test_resource_with_min(self, knora_store):
        onto_str = f"""{PREFIXES}
    <http://localhost:3333/ontology/9999/in-built/v2#testHasResource> a owl:ObjectProperty ;
        rdfs:label "Target is any Resource" ;
        knora-api:isEditable true ;
        knora-api:isLinkProperty true ;
        knora-api:isResourceProperty true ;
        knora-api:objectType knora-api:Resource ;
        salsah-gui:guiElement salsah-gui:Searchbox ;
        rdfs:subPropertyOf knora-api:hasLinkTo .
        
    <http://localhost:3333/ontology/9999/in-built/v2#TestNormalResource> a owl:Class ;
        rdfs:label "Resource" ;
        knora-api:canBeInstantiated true ;
        knora-api:isResourceClass true ;
        rdfs:subClassOf        
         [ a owl:Restriction ;
            owl:cardinality 1 ;
            owl:onProperty <http://localhost:3333/ontology/9999/in-built/v2#testHasResource> ] .
        """
        onto_store = Store()
        onto_store.load(onto_str, format=RdfFormat.TURTLE)
        result = get_list_of_potentially_problematic_cardinalities(TripleStores(onto_store, knora_store))
        assert len(result) == 1
        assert result[0].subject == "in-built:TestNormalResource"
        assert result[0].prop == "in-built:testHasResource"
        assert result[0].object_cls == "knora-api:Resource"
        assert result[0].card == "1"

    def test_segment_with_min(self, knora_store):
        onto_str = f"""{PREFIXES}
    <http://localhost:3333/ontology/9999/in-built/v2#testHasVideoSegment> a owl:ObjectProperty ;
        rdfs:label "Target is any VideoSegment" ;
        knora-api:isEditable true ;
        knora-api:isLinkProperty true ;
        knora-api:isResourceProperty true ;
        knora-api:objectType knora-api:VideoSegment ;
        salsah-gui:guiElement salsah-gui:Searchbox ;
        rdfs:subPropertyOf knora-api:hasLinkTo .
        
    <http://localhost:3333/ontology/9999/in-built/v2#TestNormalResource> a owl:Class ;
        rdfs:label "Resource" ;
        knora-api:canBeInstantiated true ;
        knora-api:isResourceClass true ;
        rdfs:subClassOf        
         [ a owl:Restriction ;
            owl:minCardinality 1 ;
            owl:onProperty <http://localhost:3333/ontology/9999/in-built/v2#testHasVideoSegment> ] .
        """
        onto_store = Store()
        onto_store.load(onto_str, format=RdfFormat.TURTLE)
        result = get_list_of_potentially_problematic_cardinalities(TripleStores(onto_store, knora_store))
        assert len(result) == 1
        assert result[0].subject == "in-built:TestNormalResource"
        assert result[0].prop == "in-built:testHasVideoSegment"
        assert result[0].object_cls == "knora-api:VideoSegment"
        assert result[0].card == "1-n"

    def test_representation_no_min(self, knora_store):
        onto_str = f"""{PREFIXES}
    <http://localhost:3333/ontology/9999/in-built/v2#testHasRepresentation> a owl:ObjectProperty ;
        rdfs:label "Target is any Representation" ;
        knora-api:isEditable true ;
        knora-api:isLinkProperty true ;
        knora-api:isResourceProperty true ;
        knora-api:objectType knora-api:Representation ;
        salsah-gui:guiElement salsah-gui:Searchbox ;
        rdfs:subPropertyOf knora-api:hasRepresentation .
        
    <http://localhost:3333/ontology/9999/in-built/v2#TestNormalResource> a owl:Class ;
        rdfs:label "Resource" ;
        knora-api:canBeInstantiated true ;
        knora-api:isResourceClass true ;
        rdfs:subClassOf        
         [ a owl:Restriction ;
            owl:minCardinality 0 ;
            owl:onProperty <http://localhost:3333/ontology/9999/in-built/v2#testHasRepresentation> ] .
        """
        onto_store = Store()
        onto_store.load(onto_str, format=RdfFormat.TURTLE)
        result = get_list_of_potentially_problematic_cardinalities(TripleStores(onto_store, knora_store))
        assert len(result) == 0

    def test_representation_not_a_knora_resource(self, knora_store):
        onto_str = f"""{PREFIXES}
    <http://localhost:3333/ontology/9999/onto/v2#testHasLinkToCardOneResource> a owl:ObjectProperty ;
        rdfs:label "Super-class" ;
        knora-api:isEditable true ;
        knora-api:isLinkProperty true ;
        knora-api:isResourceProperty true ;
        knora-api:objectType <http://localhost:3333/ontology/9999/onto/v2#CardOneResource> ;
        salsah-gui:guiElement salsah-gui:Searchbox ;
        rdfs:subPropertyOf knora-api:hasLinkTo .

    <http://localhost:3333/ontology/9999/in-built/v2#TestNormalResource> a owl:Class ;
        rdfs:label "Resource" ;
        knora-api:canBeInstantiated true ;
        knora-api:isResourceClass true ;
        rdfs:subClassOf        
         [ a owl:Restriction ;
            owl:minCardinality 1 ;
            owl:onProperty <http://localhost:3333/ontology/9999/in-built/v2#testHasLinkToCardOneResource> ] .
        """
        onto_store = Store()
        onto_store.load(onto_str, format=RdfFormat.TURTLE)
        result = get_list_of_potentially_problematic_cardinalities(TripleStores(onto_store, knora_store))
        assert len(result) == 0


if __name__ == "__main__":
    pytest.main([__file__])
