"""The results of the operations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.problems import ProblemDetails


@dataclass(frozen=True, kw_only=True)
class CreatedItem:
    """
    An item that the run wrote to the server.

    Attributes:
        context: Identifies the item, for example a [`GroupContext`][dsp_vre.vre_results.GroupContext].
        iri: The IRI of the item on the server.
    """

    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class UpdatedItem:
    """
    An item on the server that the run added parts to.

    Attributes:
        context: The context of the item.
        iri: The IRI of the item on the server.
    """

    context: Context
    iri: str


@dataclass(frozen=True, kw_only=True)
class SkippedItem:
    """
    An item of the input that exists on the server. The run does not change it.

    Attributes:
        context: The context of the item.
    """

    context: Context


class ProgressStep(Enum):
    """
    The steps of the operations, in the order of a set-up of a project.

    Attributes:
        PROJECT: [`create_project`][dsp_vre.vre_project.create_project] writes the project.
        LEGAL_SETTINGS: [`set_legal_settings`][dsp_vre.vre_project.set_legal_settings] writes the legal
            settings.
        CONTROLLED_VOCABULARIES:
            [`add_controlled_vocabulary`][dsp_vre.vre_controlled_vocabularies.add_controlled_vocabulary] writes
            the controlled vocabularies.
        GROUPS: [`add_group`][dsp_vre.vre_permissions.add_group] writes the custom groups.
        USERS: [`add_user`][dsp_vre.vre_permissions.add_user] writes the users.
        MEMBERSHIPS: [`add_membership`][dsp_vre.vre_permissions.add_membership] writes the memberships.
        DATA_MODELS: [`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the data models.
        CLASSES: [`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the classes.
        PROPERTIES: [`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the properties.
        CARDINALITIES: [`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the cardinalities of the
            classes.
        PERMISSIONS: [`set_permission_settings`][dsp_vre.vre_permissions.set_permission_settings] writes the
            permission settings. [`add_data_model`][dsp_vre.vre_data_model.add_data_model] writes the visibilities
            of the new private classes and properties, and of the files of the new classes.
    """

    PROJECT = auto()
    LEGAL_SETTINGS = auto()
    CONTROLLED_VOCABULARIES = auto()
    GROUPS = auto()
    USERS = auto()
    MEMBERSHIPS = auto()
    DATA_MODELS = auto()
    CLASSES = auto()
    PROPERTIES = auto()
    CARDINALITIES = auto()
    PERMISSIONS = auto()


@dataclass(frozen=True, kw_only=True)
class StepStarted:
    """
    Sent before the first item of a step.

    Attributes:
        step: The step.
        total: The number of items of the step.
    """

    step: ProgressStep
    total: int


@dataclass(frozen=True, kw_only=True)
class ItemDone:
    """
    Sent after each item of a step.

    Attributes:
        step: The step.
        done: The number of items of the step that are done.
        total: The number of items of the step.
    """

    step: ProgressStep
    done: int
    total: int


@dataclass(frozen=True, kw_only=True)
class StepFinished:
    """
    Sent after the last item of a step. A caller can ignore it and use `done == total` of
    [`ItemDone`][dsp_vre.vre_results.ItemDone].
    If an error of the server stops the step, the step sends no `StepFinished`.

    Attributes:
        step: The step.
    """

    step: ProgressStep


type ProgressEvent = StepStarted | ItemDone | StepFinished
"""One event that `on_progress` gets."""


@dataclass(frozen=True, kw_only=True)
class SummarySuccess:
    """
    All items are written or exist on the server.

    Attributes:
        created: The items that the run wrote to the server.
        updated: The items on the server that the run added parts to.
        skipped: The items of the input that exist on the server.
    """

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()


@dataclass(frozen=True, kw_only=True)
class PartialSuccess:
    """
    The run wrote some items. Others failed.

    Attributes:
        created: The items that the run wrote to the server.
        updated: The items on the server that the run added parts to.
        skipped: The items of the input that exist on the server.
        failed: The problems of the items that failed.
            If an error of the server stops the run, `failed` holds one problem with a
            [`ServerContext`][dsp_vre.vre_results.ServerContext].
    """

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails, ...]


@dataclass(frozen=True, kw_only=True)
class SummaryFailure:
    """
    Nothing was written. Invalid input, bad credentials or a rejection by the server.

    Attributes:
        problems: The problems that stopped the run.
    """

    problems: tuple[ProblemDetails, ...]


type SummaryResult = SummarySuccess | PartialSuccess | SummaryFailure
"""The result of an operation."""
