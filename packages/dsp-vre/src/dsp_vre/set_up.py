"""Set up a new project, or add items to a project that exists, in one call."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import pipeline
from dsp_vre._create.validation import RunInput
from dsp_vre.models.complete_input import ProjectInput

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
    dry_run: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Create the project and everything in it.

    The project must not exist. If it exists, returns a `Failure` with `AlreadyExists` and writes nothing.
    `add_to_project()` adds items to a project that exists.
    Skips the users that exist on the server.
    `on_progress` gets a `StepStarted`, an `ItemDone` for each item, and a `StepFinished` for each step.
    A step with no items in the input sends no events.

    Validates the complete input first.
    `dry_run=True` only validates and writes nothing.
    An error of the server before the first write is a `Failure`. During the writes, it stops the run with a
    `PartialSuccess` that names the complete steps.
    """
    run_input = RunInput(
        project=project,
        legal_settings=legal_settings,
        project_input=ProjectInput(
            shortcode=project.shortcode,
            permission_settings=permission_settings,
            controlled_vocabularies=tuple(controlled_vocabularies),
            data_models=tuple(data_models),
            classes=tuple(classes),
            properties=tuple(properties),
            groups=tuple(groups),
            users=tuple(users),
            memberships=tuple(memberships),
        ),
    )
    return pipeline.run(session, run_input, dry_run=dry_run, on_progress=on_progress)


def add_to_project(  # noqa: PLR0913  # one parameter for each part of the project
    session: Session,
    *,
    shortcode: str,
    legal_settings: ProjectLegalSettings | None = None,
    permission_settings: ProjectPermissionSettings | None = None,
    controlled_vocabularies: Sequence[ControlledVocabulary] = (),
    data_models: Sequence[DataModel] = (),
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
    groups: Sequence[Group] = (),
    users: Sequence[User] = (),
    memberships: Sequence[ProjectMembership] = (),
    dry_run: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Add items to the project with the shortcode. Skips the items that exist.

    The project must exist. If it does not exist, returns a `Failure` with `NotFound` and writes nothing.
    `on_progress` gets a `StepStarted`, an `ItemDone` for each item, and a `StepFinished` for each step.
    An item that exists counts as done. A step with no items in the input sends no events.

    Validates the complete input against the existing data models of the project on the server first.
    `dry_run=True` only validates and writes nothing.
    An error of the server before the first write is a `Failure`. During the writes, it stops the run with a
    `PartialSuccess` that names the complete steps.
    """
    run_input = RunInput(
        project=None,
        legal_settings=legal_settings,
        project_input=ProjectInput(
            shortcode=shortcode,
            permission_settings=permission_settings,
            controlled_vocabularies=tuple(controlled_vocabularies),
            data_models=tuple(data_models),
            classes=tuple(classes),
            properties=tuple(properties),
            groups=tuple(groups),
            users=tuple(users),
            memberships=tuple(memberships),
        ),
    )
    return pipeline.run(session, run_input, dry_run=dry_run, on_progress=on_progress)
