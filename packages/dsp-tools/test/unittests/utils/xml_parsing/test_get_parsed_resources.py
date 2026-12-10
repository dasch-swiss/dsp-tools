from copy import deepcopy

import pytest
from lxml import etree

from dsp_tools.utils.rdf_constants import KNORA_API_PREFIX
from dsp_tools.utils.rdf_constants import URN_DASCH_PLACEHOLDER
from dsp_tools.utils.xml_parsing.get_parsed_resources import _cleanup_formatted_text
from dsp_tools.utils.xml_parsing.get_parsed_resources import _create_from_local_name_to_absolute_iri_lookup
from dsp_tools.utils.xml_parsing.get_parsed_resources import _get_file_value_type
from dsp_tools.utils.xml_parsing.get_parsed_resources import _get_one_absolute_iri
from dsp_tools.utils.xml_parsing.get_parsed_resources import _get_richtext_as_string
from dsp_tools.utils.xml_parsing.get_parsed_resources import _get_simpletext_as_string
from dsp_tools.utils.xml_parsing.get_parsed_resources import _get_value_order
from dsp_tools.utils.xml_parsing.get_parsed_resources import _parse_bitstream_tag
from dsp_tools.utils.xml_parsing.get_parsed_resources import _parse_iiif_uri
from dsp_tools.utils.xml_parsing.get_parsed_resources import _parse_one_value
from dsp_tools.utils.xml_parsing.get_parsed_resources import _parse_segment_values
from dsp_tools.utils.xml_parsing.get_parsed_resources import get_parsed_resources
from dsp_tools.utils.xml_parsing.models.parsed_resource import KnoraFileValueType
from dsp_tools.utils.xml_parsing.models.parsed_resource import KnoraValueType
from dsp_tools.utils.xml_parsing.models.parsed_resource import ParsedFilePlaceholder
from dsp_tools.utils.xml_parsing.models.parsed_resource import ParsedFileValue
from dsp_tools.utils.xml_parsing.models.parsed_resource import ParsedGeolocation
from dsp_tools.utils.xml_parsing.models.parsed_resource import ParsedMigrationMetadata

HTTPS_API_URL = "https://api.stage.dasch.swiss"
HTTP_API_URL = "http://api.stage.dasch.swiss"

DEFAULT_ONTO_NAMESPACE = f"{HTTP_API_URL}/ontology/0000/default/v2#"

HAS_PROP = f"{DEFAULT_ONTO_NAMESPACE}hasProp"
RES_CLASS = f"{DEFAULT_ONTO_NAMESPACE}Class"

IRI_LOOKUP = {
    ":Class": RES_CLASS,
    ":hasProp": HAS_PROP,
    "hasColor": f"{KNORA_API_PREFIX}hasColor",
    "isRegionOf": f"{KNORA_API_PREFIX}isRegionOf",
    "hasGeometry": f"{KNORA_API_PREFIX}hasGeometry",
    "hasComment": f"{KNORA_API_PREFIX}hasComment",
    "hasLinkTo": f"{KNORA_API_PREFIX}hasLinkTo",
}


class TestParseResource:
    def test_empty(self, root_no_resources, resource_no_values):
        root = deepcopy(root_no_resources)
        root.append(resource_no_values)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_no_values"
        assert resource.res_type == RES_CLASS
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 0
        assert not resource.file_value
        assert not resource.migration_metadata

    def test_resource_with_migration_data(self, root_no_resources, resource_with_migration_data):
        root = deepcopy(root_no_resources)
        root.append(resource_with_migration_data)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_with_migration_data"
        assert resource.res_type == RES_CLASS
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 0
        assert not resource.file_value
        metadata = resource.migration_metadata
        assert isinstance(metadata, ParsedMigrationMetadata)
        assert metadata.iri == "iri"
        assert metadata.ark == "ark"
        assert metadata.creation_date == "2019-01-09T15:45:54.502951Z"

    def test_with_value(self, root_no_resources, resource_with_value):
        root = deepcopy(root_no_resources)
        root.append(resource_with_value)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_with_value"
        assert resource.res_type == RES_CLASS
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 1
        val = resource.values.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "true"
        assert val.value_type == KnoraValueType.BOOLEAN_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0
        assert not resource.file_value
        assert not resource.migration_metadata

    def test_file_value(self, root_no_resources, resource_with_file_value):
        root = deepcopy(root_no_resources)
        root.append(resource_with_file_value)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_with_file_value"
        assert resource.res_type == RES_CLASS
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 0
        assert not resource.migration_metadata
        file_val = resource.file_value
        assert isinstance(file_val, ParsedFileValue)
        assert file_val.value_type == KnoraFileValueType.AUDIO_FILE
        assert file_val.value.value == "testdata/bitstreams/test.wav"

    def test_iiif_value(self, root_no_resources, resource_with_iiif):
        root = deepcopy(root_no_resources)
        root.append(resource_with_iiif)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_with_iiif"
        assert resource.res_type == RES_CLASS
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 0
        assert not resource.migration_metadata
        file_val = resource.file_value
        assert isinstance(file_val, ParsedFileValue)
        assert file_val.value_type == KnoraFileValueType.STILL_IMAGE_IIIF

    def test_region(self, root_no_resources, resource_region):
        root = deepcopy(root_no_resources)
        root.append(resource_region)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_region"
        assert resource.res_type == f"{KNORA_API_PREFIX}Region"
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 4
        assert not resource.file_value
        assert not resource.migration_metadata

    def test_link(self, root_no_resources, resource_link):
        root = deepcopy(root_no_resources)
        root.append(resource_link)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_link"
        assert resource.res_type == f"{KNORA_API_PREFIX}LinkObj"
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 1
        assert not resource.file_value
        assert not resource.migration_metadata


class TestSegment:
    def test_video_segment(self, root_no_resources, resource_video_segment):
        root = deepcopy(root_no_resources)
        root.append(resource_video_segment)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_video_segment"
        assert resource.res_type == f"{KNORA_API_PREFIX}VideoSegment"
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 8
        keyword_1 = next(x for x in resource.values if x.value == "Keyword 1")
        assert keyword_1.xml_value_order == 0
        keyword_2 = next(x for x in resource.values if x.value == "Keyword 2")
        assert keyword_2.xml_value_order == 1
        assert not resource.file_value
        assert not resource.migration_metadata
        assert not resource.authorship_id

    def test_segment_with_authorship(self, root_no_resources, resource_video_segment):
        root = deepcopy(root_no_resources)
        segment = deepcopy(resource_video_segment)
        segment.attrib["authorship-id"] = "authorship_1"
        root.append(segment)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert parsed_res[0].authorship_id == "authorship_1"

    def test_audio_segment(self, root_no_resources, resource_audio_segment):
        root = deepcopy(root_no_resources)
        root.append(resource_audio_segment)
        parsed_res = get_parsed_resources(root, HTTPS_API_URL)
        assert len(parsed_res) == 1
        resource = parsed_res.pop(0)
        assert resource.res_id == "resource_audio_segment"
        assert resource.res_type == f"{KNORA_API_PREFIX}AudioSegment"
        assert resource.label == "lbl"
        assert not resource.permissions_id
        assert len(resource.values) == 8
        assert not resource.file_value
        assert not resource.migration_metadata

    def test_parse_segment_values(self, resource_audio_segment):
        values = _parse_segment_values(resource_audio_segment, "Audio")
        expected = [
            (f"{KNORA_API_PREFIX}isAudioSegmentOf", KnoraValueType.LINK_VALUE, "target", None, None, 0),
            (f"{KNORA_API_PREFIX}hasSegmentBounds", KnoraValueType.INTERVAL_VALUE, ("0.1", "0.234"), "public", None, 0),
            (f"{KNORA_API_PREFIX}hasTitle", KnoraValueType.SIMPLETEXT_VALUE, "Title", None, "Cmt", 0),
            (f"{KNORA_API_PREFIX}hasComment", KnoraValueType.RICHTEXT_VALUE, "<p>Comment</p>", None, None, 0),
            (f"{KNORA_API_PREFIX}hasDescription", KnoraValueType.RICHTEXT_VALUE, "<p>Description 1</p>", None, None, 0),
            (f"{KNORA_API_PREFIX}hasDescription", KnoraValueType.RICHTEXT_VALUE, "Description 2", None, None, 1),
            (f"{KNORA_API_PREFIX}hasKeyword", KnoraValueType.SIMPLETEXT_VALUE, "Keyword", None, None, 0),
            (f"{KNORA_API_PREFIX}relatesTo", KnoraValueType.LINK_VALUE, "relates_to_id", None, None, 0),
        ]
        for result, (prop, value_type, content, perm, cmt, xml_order) in zip(values, expected):
            assert result.prop_name == prop
            assert result.value == content
            assert result.value_type == value_type
            assert result.permissions_id == perm
            assert result.comment == cmt
            assert result.value_order is None
            assert result.xml_value_order == xml_order


class TestParseValues:
    def test_boolean_value_with_metadata(self):
        xml_val = etree.fromstring("""
        <boolean-prop name=":hasProp">
            <boolean permissions="public" comment="Comment on Value">true</boolean>
        </boolean-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "true"
        assert val.value_type == KnoraValueType.BOOLEAN_VALUE
        assert val.permissions_id == "public"
        assert val.comment == "Comment on Value"
        assert val.value_order is None

    def test_color_value(self):
        xml_val = etree.fromstring("""
        <color-prop name=":hasProp">
            <color>#00ff00</color>
        </color-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "#00ff00"
        assert val.value_type == KnoraValueType.COLOR_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None

    def test_color_value_several(self):
        # intentionally placed order 0 in second place to ensure value_order and xml_value_order
        # are parsed correctly and independently
        xml_val = etree.fromstring("""
        <color-prop name=":hasProp">
            <color order="1">#00ff00</color>
            <color order="0">#00ff11</color>
        </color-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 2
        val1 = result[0]
        assert val1.prop_name == HAS_PROP
        assert val1.value == "#00ff00"
        assert val1.value_type == KnoraValueType.COLOR_VALUE
        assert not val1.permissions_id
        assert not val1.comment
        assert val1.value_order == 1
        assert val1.xml_value_order == 0
        val2 = result[1]
        assert val2.prop_name == HAS_PROP
        assert val2.value == "#00ff11"
        assert val2.value_type == KnoraValueType.COLOR_VALUE
        assert not val2.permissions_id
        assert not val2.comment
        assert val2.value_order == 0
        assert val2.xml_value_order == 1

    def test_date_value(self):
        xml_val = etree.fromstring("""
        <date-prop name=":hasProp">
            <date>JULIAN:BCE:0700:BCE:0600</date>
        </date-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "JULIAN:BCE:0700:BCE:0600"
        assert val.value_type == KnoraValueType.DATE_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_decimal_value(self):
        xml_val = etree.fromstring("""
        <decimal-prop name=":hasProp">
            <decimal>2.71</decimal>
        </decimal-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "2.71"
        assert val.value_type == KnoraValueType.DECIMAL_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_geometry_value(self):
        xml_val = etree.fromstring("""
        <geometry-prop name="hasGeometry">
            <geometry>{}</geometry>
        </geometry-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == f"{KNORA_API_PREFIX}hasGeometry"
        assert val.value == "{}"
        assert val.value_type == KnoraValueType.GEOM_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_geolocation_value(self):
        xml_val = etree.fromstring("""
        <geolocation-prop name=":hasProp">
            <geolocation crs="CRS84" longitude="8.550" latitude="47.37"/>
        </geolocation-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == ParsedGeolocation("CRS84", {"longitude": "8.550", "latitude": "47.37"})
        assert val.value_type == KnoraValueType.GEOLOCATION_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None

    def test_geolocation_value_projected(self):
        xml_val = etree.fromstring("""
        <geolocation-prop name=":hasProp">
            <geolocation crs="LV95" easting="2600000" northing="1200000" comment="a comment" order="1"/>
        </geolocation-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.value == ParsedGeolocation("LV95", {"easting": "2600000", "northing": "1200000"})
        assert val.comment == "a comment"
        assert val.value_order == 1

    @pytest.mark.parametrize("elevation", ["-412.50", "0"])
    def test_geolocation_value_elevation_kept_as_written_outside_ordinates(self, elevation: str):
        xml_val = etree.fromstring(f"""
        <geolocation-prop name=":hasProp">
            <geolocation crs="CRS84" longitude="8.550" latitude="47.37" elevation="{elevation}"/>
        </geolocation-prop>
        """)
        val = _parse_one_value(xml_val, IRI_LOOKUP).pop(0)
        assert val.value == ParsedGeolocation("CRS84", {"longitude": "8.550", "latitude": "47.37"}, elevation=elevation)

    def test_geolocation_value_keeps_every_ordinate_it_is_given(self):
        # the pair is checked later, so that the message can say which attributes were found
        xml_val = etree.fromstring("""
        <geolocation-prop name=":hasProp">
            <geolocation crs="LV95" longitude="8.55"/>
        </geolocation-prop>
        """)
        val = _parse_one_value(xml_val, IRI_LOOKUP).pop(0)
        assert val.value == ParsedGeolocation("LV95", {"longitude": "8.55"})

    def test_geoname_value(self):
        xml_val = etree.fromstring("""
        <geoname-prop name=":hasProp">
            <geoname>1111111 </geoname>
        </geoname-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "1111111"
        assert val.value_type == KnoraValueType.GEONAME_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_integer_value(self):
        xml_val = etree.fromstring("""
        <integer-prop name=":hasProp">
            <integer>1</integer>
        </integer-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "1"
        assert val.value_type == KnoraValueType.INT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_list_value(self):
        xml_val = etree.fromstring("""
        <list-prop list="firstList" name=":hasProp">
            <list>n1 </list>
        </list-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == ("firstList", "n1")
        assert val.value_type == KnoraValueType.LIST_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_list_value_none(self):
        xml_val = etree.fromstring("""
        <list-prop list="firstList" name=":hasProp">
            <list></list>
        </list-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == ("firstList", None)
        assert val.value_type == KnoraValueType.LIST_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_list_value_iri(self):
        xml_val = etree.fromstring("""
        <list-prop name=":hasProp" list="">
            <list>http://rdfh.ch/lists/0001/uuid</list>
        </list-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == ("", "http://rdfh.ch/lists/0001/uuid")
        assert val.value_type == KnoraValueType.LIST_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_list_value_several(self):
        xml_val = etree.fromstring("""
        <list-prop list="firstList" name=":hasProp">
            <list order="0">n1</list>
            <list order="1">n2</list>
        </list-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 2
        val1 = result[0]
        assert val1.prop_name == HAS_PROP
        assert val1.value == ("firstList", "n1")
        assert val1.value_type == KnoraValueType.LIST_VALUE
        assert not val1.permissions_id
        assert not val1.comment
        assert val1.value_order == 0
        assert val1.xml_value_order == 0
        val2 = result[1]
        assert val2.prop_name == HAS_PROP
        assert val2.value == ("firstList", "n2")
        assert val2.value_type == KnoraValueType.LIST_VALUE
        assert not val2.permissions_id
        assert not val2.comment
        assert val2.value_order == 1
        assert val2.xml_value_order == 1

    def test_resptr_value(self):
        xml_val = etree.fromstring("""
        <resptr-prop name=":hasProp">
            <resptr>id_1</resptr>
        </resptr-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "id_1"
        assert val.value_type == KnoraValueType.LINK_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_resptr_value_none(self):
        xml_val = etree.fromstring("""
        <resptr-prop name=":hasProp">
            <resptr></resptr>
        </resptr-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == None  # noqa: E711 Comparison to `None`
        assert val.value_type == KnoraValueType.LINK_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_region_preview_value(self):
        xml_val = etree.fromstring("""
        <region-preview-prop name=":hasProp">
            <region-preview>id_1</region-preview>
        </region-preview-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "id_1"
        assert val.value_type == KnoraValueType.REGION_PREVIEW_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_text_richtext_value(self):
        xml_val = etree.fromstring("""
        <text-prop name=":hasProp">
            <text encoding="xml"><p>Text</p></text>
        </text-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "<p>Text</p>"
        assert val.value_type == KnoraValueType.RICHTEXT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_text_richtext_value_none(self):
        xml_val = etree.fromstring("""
        <text-prop name=":hasProp">
            <text encoding="xml"></text>
        </text-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == None  # noqa: E711 Comparison to `None`
        assert val.value_type == KnoraValueType.RICHTEXT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_text_richtext_escaped_characters(self):
        xml_val = etree.fromstring("""
        <text-prop name=":hasProp">
            <text encoding="xml">&amp;</text>
        </text-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "&amp;"
        assert val.value_type == KnoraValueType.RICHTEXT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_text_simpletext_value(self):
        xml_val = etree.fromstring("""
        <text-prop name=":hasProp">
            <text encoding="utf8" order="0"> Text</text>
        </text-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "Text"
        assert val.value_type == KnoraValueType.SIMPLETEXT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order == 0
        assert val.xml_value_order == 0

    def test_text_simpletext_value_no_text(self):
        xml_val = etree.fromstring("""
        <text-prop name=":hasProp">
            <text encoding="utf8"></text>
        </text-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert not val.value
        assert val.value_type == KnoraValueType.SIMPLETEXT_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_time_value(self):
        xml_val = etree.fromstring("""
        <time-prop name=":hasProp">
            <time>2019-10-23T13:45:12.01-14:00</time>
        </time-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "2019-10-23T13:45:12.01-14:00"
        assert val.value_type == KnoraValueType.TIME_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0

    def test_uri_value(self):
        xml_val = etree.fromstring("""
        <uri-prop name=":hasProp">
            <uri>https://dasch.swiss</uri>
        </uri-prop>
        """)
        result = _parse_one_value(xml_val, IRI_LOOKUP)
        assert len(result) == 1
        val = result.pop(0)
        assert val.prop_name == HAS_PROP
        assert val.value == "https://dasch.swiss"
        assert val.value_type == KnoraValueType.URI_VALUE
        assert not val.permissions_id
        assert not val.comment
        assert val.value_order is None
        assert val.xml_value_order == 0


class TestParseFileValues:
    def test_iiif_no_legal_info(self):
        xml_val = etree.fromstring("""
        <iiif-uri>
            https://iiif.uri/full.jpg
        </iiif-uri>
        """)
        val = _parse_iiif_uri(xml_val)
        assert val.value.value == "https://iiif.uri/full.jpg"
        assert val.value_type == KnoraFileValueType.STILL_IMAGE_IIIF
        assert not val.metadata.license_iri
        assert not val.metadata.copyright_holder
        assert not val.metadata.authorship_id
        assert not val.metadata.permissions_id

    def test_iiif_with_legal_info_and_whitespaces(self):
        xml_val = etree.fromstring("""
        <iiif-uri license="license_iri"
                  copyright-holder="copy"
                  authorship-id="auth"
        >
        https://iiif.uri/full.jpg
        </iiif-uri>
        """)
        val = _parse_iiif_uri(xml_val)
        assert val.value.value == "https://iiif.uri/full.jpg"
        assert val.value_type == KnoraFileValueType.STILL_IMAGE_IIIF
        assert val.metadata.license_iri == "license_iri"
        assert val.metadata.copyright_holder == "copy"
        assert val.metadata.authorship_id == "auth"
        assert not val.metadata.permissions_id

    def test_bitstream_with_permissions_and_whitespaces(self):
        xml_val = etree.fromstring("""
        <bitstream permissions="public">
            this/is/filepath/file.z
        </bitstream>
        """)
        val = _parse_bitstream_tag(xml_val)
        assert val.value.value == "this/is/filepath/file.z"
        assert val.value_type == KnoraFileValueType.ARCHIVE_FILE
        assert not val.metadata.license_iri
        assert not val.metadata.copyright_holder
        assert not val.metadata.authorship_id
        assert val.metadata.permissions_id == "public"

    def test_bitstream_with_legal_info_and_whitespaces(self):
        xml_val = etree.fromstring("""
        <bitstream license="http://rdfh.ch/licenses/unknown"
                   copyright-holder="DaSCH"
                   authorship-id="authorship_1"
        >
            this/is/filepath/file.z
        </bitstream>
        """)
        val = _parse_bitstream_tag(xml_val)
        assert val.value.value == "this/is/filepath/file.z"
        assert val.value_type == KnoraFileValueType.ARCHIVE_FILE
        assert val.metadata.license_iri == "http://rdfh.ch/licenses/unknown"
        assert val.metadata.copyright_holder == "DaSCH"
        assert val.metadata.authorship_id == "authorship_1"
        assert not val.metadata.permissions_id

    def test_bitstream_placeholder(self):
        xml_val = etree.fromstring("""
        <bitstream license="http://rdfh.ch/licenses/unknown"
                   copyright-holder="DaSCH"
        ><placeholder-file type="StillImageRepresentation"/></bitstream>
        """)
        val = _parse_bitstream_tag(xml_val)
        assert isinstance(val.value, ParsedFilePlaceholder)
        assert val.value.value == URN_DASCH_PLACEHOLDER
        assert val.value_type == KnoraFileValueType.STILL_IMAGE_FILE
        assert val.metadata.license_iri == "http://rdfh.ch/licenses/unknown"
        assert val.metadata.copyright_holder == "DaSCH"
        assert val.metadata.authorship_id is None
        assert not val.metadata.permissions_id


class TestFileTypeInfo:
    @pytest.mark.parametrize(
        "file_name", ["test.zip", "test.tar", "test.gz", "test.z", "test.tgz", "test.gzip", "test.7z"]
    )
    def test_archive(self, file_name: str):
        assert _get_file_value_type(file_name) == KnoraFileValueType.ARCHIVE_FILE

    @pytest.mark.parametrize("file_name", ["test.mp3", "test.wav"])
    def test_audio(self, file_name: str):
        assert _get_file_value_type(file_name) == KnoraFileValueType.AUDIO_FILE

    @pytest.mark.parametrize(
        "file_name",
        ["test.pdf", "test.DOC", "test.docx", "test.xls", "test.xlsx", "test.ppt", "test.pptx", "test.epub"],
    )
    def test_document(self, file_name: str):
        assert _get_file_value_type(file_name) == KnoraFileValueType.DOCUMENT_FILE

    def test_moving_image(self):
        assert _get_file_value_type("test.mp4") == KnoraFileValueType.MOVING_IMAGE_FILE

    @pytest.mark.parametrize(
        "file_name", ["test.jpg", "test.jpeg", "path/test.jp2", "test.png", "test.tif", "test.tiff", "test.jpx"]
    )
    def test_still_image(self, file_name: str):
        assert _get_file_value_type(file_name) == KnoraFileValueType.STILL_IMAGE_FILE

    def test_svg_image(self):
        assert _get_file_value_type("test.svg") == KnoraFileValueType.STILL_IMAGE_SVG

    @pytest.mark.parametrize(
        "file_name",
        [
            "path/test.odd",
            "test.rng",
            "test.txt",
            "test.htm",
            "test.html",
            "test.xml",
            "test.xsd",
            "test.xsl",
            "test.csv",
            "test.json",
        ],
    )
    def test_text(self, file_name: str):
        assert _get_file_value_type(file_name) == KnoraFileValueType.TEXT_FILE

    def test_unknown(self):
        assert not _get_file_value_type("file.unknown")

    def test_none(self):
        assert not _get_file_value_type(None)


def test_create_from_local_name_to_absolute_iri_lookup(root_with_2_resources):
    result = _create_from_local_name_to_absolute_iri_lookup(root_with_2_resources, HTTP_API_URL)
    expected = {
        ":minimalResource": f"{DEFAULT_ONTO_NAMESPACE}minimalResource",
        "hasLinkTo": f"{KNORA_API_PREFIX}hasLinkTo",
    }
    assert result == expected


@pytest.mark.parametrize(
    ("local_name", "expected"),
    [
        (":defaultOnto", f"{DEFAULT_ONTO_NAMESPACE}defaultOnto"),
        ("knora-api:localName", f"{KNORA_API_PREFIX}localName"),
        ("knoraApiNoPrefix", f"{KNORA_API_PREFIX}knoraApiNoPrefix"),
        ("other-onto:localName", f"{HTTP_API_URL}/ontology/0000/other-onto/v2#localName"),
        ("default:withDefaultOnto", f"{DEFAULT_ONTO_NAMESPACE}withDefaultOnto"),
    ],
)
def test_get_one_absolute_iri(local_name, expected):
    result = _get_one_absolute_iri(local_name, "0000", "default", HTTP_API_URL)
    assert result == expected


@pytest.mark.parametrize(
    ("input_val", "expected"),
    [
        ('<text encoding="utf8">Text (Special &amp; Ampersand)</text>', "Text (Special & Ampersand)"),
        ('<text encoding="utf8"></text>', None),
        ('<text encoding="utf8">&lt; Hallo <foobar>inner</foobar> tail</text>', "< Hallo <foobar>inner</foobar> tail"),
        ('<text encoding="utf8">   </text>', ""),
        (
            """<author>
            Cavanagh, Annie
        </author>""",
            "Cavanagh, Annie",
        ),
        ('<text encoding="utf8">text &lt;not a tag&gt; text</text>', "text <not a tag> text"),
        ('<hasKeyword permissions="public">Keyword&#10;</hasKeyword>', "Keyword"),
        (
            """<text>
    Text line 1

            line 2
    Third line ...

    </text>""",
            "Text line 1\n\nline 2\nThird line ...",
        ),
    ],
)
def test_get_simpletext_as_string(input_val, expected):
    result = _get_simpletext_as_string(etree.fromstring(input_val))
    assert result == expected


def test_get_richtext_as_string_using_text_tags():
    user_value = "<text>Using also text tags that should stay.</text>"
    original = etree.fromstring(f'  <text encoding="xml">{user_value}</text>  ')
    result = _get_richtext_as_string(original)
    assert result == user_value


def test_get_richtext_as_string_with_paragraph():
    user_value = "<p>With paragraph.</p>"
    original = etree.fromstring(f'\n<text encoding="xml">{user_value}</text>\n')
    result = _get_richtext_as_string(original)
    assert result == user_value


def test_cleanup_formatted_text():
    original = """

        This is <em>italicized and <strong>bold</strong></em> text!
        It contains <code>monospace text  that   preserves whitespaces and &amp; HTML-escapes</code>.
        The same <pre>is   true   for   preformatted   text</pre>.

        It    contains    multiple    whitespaces	and		tabstops.<br/><br/>
        Line breaks must be done with <code><br/></code> tags.<br/>
        Otherwise they will be removed.<br/><br/>

        It contains links to a resource:
        <a class="salsah-link" href="IRI:test_thing_0:IRI">test_thing_0</a>

    """
    expected = (
        "This is <em>italicized and <strong>bold</strong></em> text! "
        "It contains <code>monospace text  that   preserves whitespaces and &amp; HTML-escapes</code>. "
        "The same <pre>is   true   for   preformatted   text</pre>. "
        "It contains multiple whitespaces and tabstops.<br/><br/>"
        "Line breaks must be done with <code><br/></code> tags.<br/>"
        "Otherwise they will be removed.<br/><br/>"
        "It contains links to a resource: "
        '<a class="salsah-link" href="IRI:test_thing_0:IRI">test_thing_0</a>'
    )
    result = _cleanup_formatted_text(original)
    assert result == expected


@pytest.mark.parametrize(
    ("inpt", "expected"),
    [
        ({}, None),
        ({"permissions": "public"}, None),
        ({"order": "0"}, 0),
        ({"order": "5"}, 5),
    ],
)
def test_get_value_order(inpt, expected):
    # creating an element and adding it as an attribute is necessary for typing
    result = _get_value_order(etree.Element("val", attrib=inpt).attrib)
    assert result == expected


class TestResourceAuthorshipId:
    def test_threads_authorship_id(self, root_no_resources):
        root = deepcopy(root_no_resources)
        root.append(etree.fromstring('<resource label="lbl" restype=":Class" id="res" authorship-id="auth_1"/>'))
        resource = get_parsed_resources(root, HTTPS_API_URL).pop(0)
        assert resource.authorship_id == "auth_1"

    def test_no_authorship_id(self, root_no_resources):
        root = deepcopy(root_no_resources)
        root.append(etree.fromstring('<resource label="lbl" restype=":Class" id="res"/>'))
        resource = get_parsed_resources(root, HTTPS_API_URL).pop(0)
        assert resource.authorship_id is None
