import dataclasses
import inspect
from collections.abc import Callable
from typing import Any

import pytest

from dsp_vre.permissions import project_permissions
from dsp_vre.permissions import restricted_view
from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
from dsp_vre.permissions.models.project_permission_settings import RestrictedPercent
from dsp_vre.permissions.models.project_permission_settings import RestrictedSquare
from dsp_vre.permissions.models.project_permission_settings import Watermark
from dsp_vre.project import legal
from dsp_vre.project import projects
from dsp_vre.project.models.legal_settings import ProjectLegalSettings
from dsp_vre.project.models.project import Descriptions
from dsp_vre.project.models.project import Project

FACTORIES: list[tuple[Callable[..., Any], type]] = [
    (projects.project, Project),
    (projects.descriptions, Descriptions),
    (legal.settings, ProjectLegalSettings),
    (project_permissions.settings, ProjectPermissionSettings),
    (restricted_view.percent, RestrictedPercent),
    (restricted_view.square, RestrictedSquare),
    (restricted_view.watermark, Watermark),
]


@pytest.mark.parametrize(("factory", "dataclass_type"), FACTORIES)
def test_factory_parameters_match_dataclass_fields(factory: Callable[..., Any], dataclass_type: type) -> None:
    params = inspect.signature(factory).parameters
    assert set(params) == {f.name for f in dataclasses.fields(dataclass_type)}
    assert all(p.kind == inspect.Parameter.KEYWORD_ONLY for p in params.values())


@pytest.mark.parametrize(("factory", "dataclass_type"), FACTORIES)
def test_factory_defaults_match_dataclass_defaults(factory: Callable[..., Any], dataclass_type: type) -> None:
    params = inspect.signature(factory).parameters
    for field in dataclasses.fields(dataclass_type):
        expected = inspect.Parameter.empty if field.default is dataclasses.MISSING else field.default
        assert params[field.name].default == expected, field.name
