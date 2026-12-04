"""Set up a complete project in one call."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.data_model import DataModel
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.results import ProgressEvent
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session
    from dsp_vre.permissions.models.project_permission_settings import ProjectPermissionSettings
    from dsp_vre.permissions.models.users import Group
    from dsp_vre.permissions.models.users import ProjectMembership
    from dsp_vre.permissions.models.users import User
    from dsp_vre.project.models.legal_settings import ProjectLegalSettings
    from dsp_vre.project.models.project import Project


def set_up_project(  # noqa: PLR0913  # one parameter for each part of the project
    session: Session,
    *,
    project: Project,
    legal_settings: ProjectLegalSettings | None = None,
    permission_settings: ProjectPermissionSettings | None = None,
    controlled_vocabularies: Sequence[ControlledVocabulary] = (),
    data_models: Sequence[DataModel] = (),
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
    groups: Sequence[Group] = (),
    users: Sequence[User] = (),
    memberships: Sequence[ProjectMembership] = (),
    fail_if_project_exists: bool = False,
    dry_run: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Create the project and everything in it. Skips the items that exist.

    `fail_if_project_exists=True` returns a `Failure` with `AlreadyExists` if the project exists, and writes nothing.
    `on_progress` gets a `StepStarted`, an `ItemDone` for each item, and a `StepFinished` for each step.
    An item that exists counts as done. A step with no items in the input sends no events.

    Validates the complete input against the existing data models of the project on the server first.
    `dry_run=True` only validates and writes nothing.
    """
    raise NotImplementedError
