"""The project and its legal settings: the factories, the dataclasses and the operations."""

from dsp_vre._project.legal import legal_settings
from dsp_vre._project.models.legal_settings import License
from dsp_vre._project.models.legal_settings import ProjectLegalSettings
from dsp_vre._project.models.problems import ProjectProblem
from dsp_vre._project.models.project import Project
from dsp_vre._project.operations import create_or_skip_project
from dsp_vre._project.operations import create_project
from dsp_vre._project.operations import set_legal_settings
from dsp_vre._project.projects import project

__all__ = [
    "License",
    "Project",
    "ProjectLegalSettings",
    "ProjectProblem",
    "create_or_skip_project",
    "create_project",
    "legal_settings",
    "project",
    "set_legal_settings",
]
