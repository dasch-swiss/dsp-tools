"""
Each factory has one keyword-only parameter for each field of its dataclass, with the same default.

A data model, a class or a property is the exception: its factory takes the field `name` as the only positional
parameter. The data model factory calls this parameter `names`, because it takes `DataModelNames`.
"""

import dataclasses
import importlib
import inspect

import pytest

# the factories of these dataclass modules take the field `name` as a positional parameter
POSITIONAL_NAME = {"data_model.models.classes", "data_model.models.properties", "data_model.models.data_model"}
# `PartOf` is in the module of the classes, but has no name
NO_NAME = {"PartOf"}
# the parameter for a field, where it has another name
PARAMETER_NAMES = {("DataModel", "name"): "names"}

# factory module, factory, dataclass module, dataclass
FACTORIES = [
    ("data_model.classes", "plain", "data_model.models.classes", "PlainClass"),
    ("data_model.classes", "compressed_archive", "data_model.models.classes", "CompressedArchiveClass"),
    ("data_model.classes", "audio", "data_model.models.classes", "AudioClass"),
    ("data_model.classes", "document", "data_model.models.classes", "DocumentClass"),
    ("data_model.classes", "video", "data_model.models.classes", "VideoClass"),
    ("data_model.classes", "image", "data_model.models.classes", "ImageClass"),
    ("data_model.classes", "text", "data_model.models.classes", "TextClass"),
    ("data_model.compound_objects", "part_of", "data_model.models.classes", "PartOf"),
    ("data_model.compound_objects", "is_part_of", "data_model.models.properties", "IsPartOfProperty"),
    ("data_model.compound_objects", "seqnum", "data_model.models.properties", "SeqnumProperty"),
    ("data_model.data_models", "data_model", "data_model.models.data_model", "DataModel"),
    ("data_model.properties", "boolean", "data_model.models.properties", "BooleanProperty"),
    ("data_model.properties", "color", "data_model.models.properties", "ColorProperty"),
    ("data_model.properties", "date", "data_model.models.properties", "DateProperty"),
    ("data_model.properties", "decimal", "data_model.models.properties", "DecimalProperty"),
    ("data_model.properties", "geolocation", "data_model.models.properties", "GeolocationProperty"),
    ("data_model.properties", "geoname", "data_model.models.properties", "GeonameProperty"),
    ("data_model.properties", "integer", "data_model.models.properties", "IntegerProperty"),
    ("data_model.properties", "region_preview", "data_model.models.properties", "RegionPreviewProperty"),
    ("data_model.properties", "text_one_line", "data_model.models.properties", "TextOneLineProperty"),
    ("data_model.properties", "text_multi_line", "data_model.models.properties", "TextMultiLineProperty"),
    ("data_model.properties", "text_formatted", "data_model.models.properties", "TextFormattedProperty"),
    ("data_model.properties", "time", "data_model.models.properties", "TimeProperty"),
    ("data_model.properties", "uri", "data_model.models.properties", "UriProperty"),
    ("data_model.properties", "comment", "data_model.models.properties", "CommentProperty"),
    ("data_model.properties", "link", "data_model.models.properties", "LinkProperty"),
    ("data_model.properties", "link_to_class_with_file", "data_model.models.properties", "LinkToClassWithFileProperty"),
    ("data_model.properties", "controlled_vocabulary", "data_model.models.properties", "ControlledVocabularyProperty"),
    ("permissions.groups", "group", "permissions.models.users", "Group"),
    ("permissions.memberships", "membership", "permissions.models.users", "ProjectMembership"),
    ("permissions.users", "user_account", "permissions.models.users", "UserAccount"),
    (
        "permissions.project_permissions",
        "settings",
        "permissions.models.project_permission_settings",
        "ProjectPermissionSettings",
    ),
    ("permissions.restricted_view", "percent", "permissions.models.project_permission_settings", "RestrictedPercent"),
    ("permissions.restricted_view", "square", "permissions.models.project_permission_settings", "RestrictedSquare"),
    ("permissions.restricted_view", "watermark", "permissions.models.project_permission_settings", "Watermark"),
    ("permissions.users", "user", "permissions.models.users", "User"),
    ("project.legal", "settings", "project.models.legal_settings", "ProjectLegalSettings"),
    ("project.projects", "project", "project.models.project", "Project"),
    ("names", "class_name", "models.names", "ClassName"),
    ("names", "property_name", "models.names", "PropertyName"),
    ("refs", "controlled_vocabulary_ref", "models.refs", "ControlledVocabularyRef"),
    ("refs", "external_iri", "models.refs", "ExternalIri"),
    ("texts", "label", "models.texts", "Label"),
    ("texts", "comment", "models.texts", "Comment"),
    ("texts", "description", "models.texts", "Description"),
    (
        "controlled_vocabularies.controlled_vocabularies",
        "controlled_vocabulary",
        "controlled_vocabularies.models.controlled_vocabulary",
        "ControlledVocabulary",
    ),
    (
        "controlled_vocabularies.controlled_vocabularies",
        "node",
        "controlled_vocabularies.models.controlled_vocabulary",
        "ControlledVocabularyNode",
    ),
]


def _load(
    factory_module: str, factory: str, dataclass_module: str, dataclass_name: str
) -> tuple[inspect.Signature, type]:
    func = getattr(importlib.import_module(f"dsp_vre.{factory_module}"), factory)
    cls = getattr(importlib.import_module(f"dsp_vre.{dataclass_module}"), dataclass_name)
    return inspect.signature(func), cls


def _parameter(dataclass_name: str, field: str) -> str:
    return PARAMETER_NAMES.get((dataclass_name, field), field)


def _positional(dataclass_module: str, dataclass_name: str) -> list[str]:
    if dataclass_module in POSITIONAL_NAME and dataclass_name not in NO_NAME:
        return [_parameter(dataclass_name, "name")]
    return []


@pytest.mark.parametrize(("factory_module", "factory", "dataclass_module", "dataclass_name"), FACTORIES)
def test_factory_parameters_match_dataclass_fields(
    factory_module: str, factory: str, dataclass_module: str, dataclass_name: str
) -> None:
    signature, cls = _load(factory_module, factory, dataclass_module, dataclass_name)
    parameters = signature.parameters.values()
    positional = [p.name for p in parameters if p.kind == inspect.Parameter.POSITIONAL_ONLY]
    keyword = {p.name for p in parameters if p.kind == inspect.Parameter.KEYWORD_ONLY}
    assert positional == _positional(dataclass_module, dataclass_name)
    assert len(positional) + len(keyword) == len(parameters)
    assert {*positional, *keyword} == {_parameter(dataclass_name, f.name) for f in dataclasses.fields(cls)}


@pytest.mark.parametrize(("factory_module", "factory", "dataclass_module", "dataclass_name"), FACTORIES)
def test_factory_defaults_match_dataclass_defaults(
    factory_module: str, factory: str, dataclass_module: str, dataclass_name: str
) -> None:
    signature, cls = _load(factory_module, factory, dataclass_module, dataclass_name)
    for field in dataclasses.fields(cls):
        expected = inspect.Parameter.empty if field.default is dataclasses.MISSING else field.default
        assert signature.parameters[_parameter(dataclass_name, field.name)].default == expected, field.name
