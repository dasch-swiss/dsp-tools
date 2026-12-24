from dsp_vre._serialisation.models.parsed_project import ParsedGroup
from dsp_vre._serialisation.models.parsed_project import ParsedGroupDescription
from dsp_vre._serialisation.models.parsed_project import ParsedProjectMetadata
from dsp_vre._serialisation.project import serialise_one_group
from dsp_vre._serialisation.project import serialise_project
from test.unittests._serialisation.constants import PROJECT_IRI


class TestSerialiseGroup:
    def test_one_group(self):
        expected = {
            "name": "NewGroup",
            "descriptions": [
                {"value": "NewGroupDescription", "language": "en"},
                {"value": "NeueGruppenBeschreibung", "language": "de"},
            ],
            "project": PROJECT_IRI,
            "status": True,
            "selfjoin": False,
        }
        group = ParsedGroup(
            "NewGroup",
            descriptions=[
                ParsedGroupDescription("en", "NewGroupDescription"),
                ParsedGroupDescription("de", "NeueGruppenBeschreibung"),
            ],
        )
        result = serialise_one_group(group, PROJECT_IRI)
        assert result == expected


class TestSerialiseProject:
    def test_with_license(self):
        proj = ParsedProjectMetadata(
            shortcode="0001",
            shortname="name",
            longname="long",
            descriptions={"en": "english", "de": "german"},
            keywords=["test"],
            enabled_licenses=["license"],
        )
        expected = {
            "shortcode": "0001",
            "shortname": "name",
            "longname": "long",
            "description": [{"language": "en", "value": "english"}, {"language": "de", "value": "german"}],
            "keywords": ["test"],
            "status": True,
            "selfjoin": False,
            "enabledLicenses": ["license"],
        }
        result = serialise_project(proj)
        assert result == expected

    def test_no_license(self):
        proj = ParsedProjectMetadata(
            shortcode="0001",
            shortname="name",
            longname="long",
            descriptions={"en": "english"},
            keywords=["test"],
            enabled_licenses=[],
        )
        expected = {
            "shortcode": "0001",
            "shortname": "name",
            "longname": "long",
            "description": [{"language": "en", "value": "english"}],
            "keywords": ["test"],
            "status": True,
            "selfjoin": False,
        }
        result = serialise_project(proj)
        assert result == expected
