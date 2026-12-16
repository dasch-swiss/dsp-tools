"""
Each factory has one keyword-only parameter for each field of its dataclass, with the same default.

A data model, a class or a property is the exception: its factory takes the field `name` as the only positional
parameter. The data model factory calls this parameter `names`, because it takes `DataModelNames`.
"""

import dataclasses
import importlib
import inspect

import pytest

from dsp_vre import vre_data_model

# the factories of these dataclasses take the field `name` as a positional parameter
POSITIONAL_NAME = {"DataModel", *(name for name in vre_data_model.__all__ if name.endswith(("Class", "Property")))}
# the parameter for a field, where it has another name
PARAMETER_NAMES = {("DataModel", "name"): "names"}

# public module, factory, dataclass
FACTORIES = [
    ("vre_data_model", "plain_class", "PlainClass"),
    ("vre_data_model", "compressed_archive_class", "CompressedArchiveClass"),
    ("vre_data_model", "audio_class", "AudioClass"),
    ("vre_data_model", "document_class", "DocumentClass"),
    ("vre_data_model", "video_class", "VideoClass"),
    ("vre_data_model", "image_class", "ImageClass"),
    ("vre_data_model", "text_class", "TextClass"),
    ("vre_data_model", "part_of", "PartOf"),
    ("vre_data_model", "is_part_of_property", "IsPartOfProperty"),
    ("vre_data_model", "seqnum_property", "SeqnumProperty"),
    ("vre_data_model", "data_model", "DataModel"),
    ("vre_data_model", "boolean_property", "BooleanProperty"),
    ("vre_data_model", "color_property", "ColorProperty"),
    ("vre_data_model", "date_property", "DateProperty"),
    ("vre_data_model", "decimal_property", "DecimalProperty"),
    ("vre_data_model", "geolocation_property", "GeolocationProperty"),
    ("vre_data_model", "geoname_property", "GeonameProperty"),
    ("vre_data_model", "integer_property", "IntegerProperty"),
    ("vre_data_model", "region_preview_property", "RegionPreviewProperty"),
    ("vre_data_model", "text_one_line_property", "TextOneLineProperty"),
    ("vre_data_model", "text_multi_line_property", "TextMultiLineProperty"),
    ("vre_data_model", "text_formatted_property", "TextFormattedProperty"),
    ("vre_data_model", "time_property", "TimeProperty"),
    ("vre_data_model", "uri_property", "UriProperty"),
    ("vre_data_model", "comment_property", "CommentProperty"),
    ("vre_data_model", "link_property", "LinkProperty"),
    ("vre_data_model", "link_to_class_with_file_property", "LinkToClassWithFileProperty"),
    ("vre_data_model", "controlled_vocabulary_property", "ControlledVocabularyProperty"),
    ("vre_permissions", "group", "Group"),
    ("vre_permissions", "membership", "ProjectMembership"),
    ("vre_permissions", "user_account", "UserAccount"),
    ("vre_permissions", "permission_settings", "ProjectPermissionSettings"),
    ("vre_permissions", "restricted_percent", "RestrictedPercent"),
    ("vre_permissions", "restricted_square", "RestrictedSquare"),
    ("vre_permissions", "watermark", "Watermark"),
    ("vre_permissions", "user", "User"),
    ("vre_project", "legal_settings", "ProjectLegalSettings"),
    ("vre_project", "project", "Project"),
    ("vre_data_model", "class_name", "ClassName"),
    ("vre_data_model", "property_name", "PropertyName"),
    ("vre_data_model", "controlled_vocabulary_ref", "ControlledVocabularyRef"),
    ("vre_data_model", "external_iri", "ExternalIri"),
    ("vre_texts", "label", "Label"),
    ("vre_texts", "comment", "Comment"),
    ("vre_texts", "description", "Description"),
    ("vre_controlled_vocabularies", "controlled_vocabulary", "ControlledVocabulary"),
    ("vre_controlled_vocabularies", "node", "ControlledVocabularyNode"),
]


def _load(module: str, factory: str, dataclass_name: str) -> tuple[inspect.Signature, type]:
    public_module = importlib.import_module(f"dsp_vre.{module}")
    return inspect.signature(getattr(public_module, factory)), getattr(public_module, dataclass_name)


def _parameter(dataclass_name: str, field: str) -> str:
    return PARAMETER_NAMES.get((dataclass_name, field), field)


def _positional(dataclass_name: str) -> list[str]:
    if dataclass_name in POSITIONAL_NAME:
        return [_parameter(dataclass_name, "name")]
    return []


@pytest.mark.parametrize(("module", "factory", "dataclass_name"), FACTORIES)
def test_factory_parameters_match_dataclass_fields(module: str, factory: str, dataclass_name: str) -> None:
    signature, cls = _load(module, factory, dataclass_name)
    parameters = signature.parameters.values()
    positional = [p.name for p in parameters if p.kind == inspect.Parameter.POSITIONAL_ONLY]
    keyword = {p.name for p in parameters if p.kind == inspect.Parameter.KEYWORD_ONLY}
    assert positional == _positional(dataclass_name)
    assert len(positional) + len(keyword) == len(parameters)
    assert {*positional, *keyword} == {_parameter(dataclass_name, f.name) for f in dataclasses.fields(cls)}


@pytest.mark.parametrize(("module", "factory", "dataclass_name"), FACTORIES)
def test_factory_defaults_match_dataclass_defaults(module: str, factory: str, dataclass_name: str) -> None:
    signature, cls = _load(module, factory, dataclass_name)
    for field in dataclasses.fields(cls):
        expected = inspect.Parameter.empty if field.default is dataclasses.MISSING else field.default
        assert signature.parameters[_parameter(dataclass_name, field.name)].default == expected, field.name
