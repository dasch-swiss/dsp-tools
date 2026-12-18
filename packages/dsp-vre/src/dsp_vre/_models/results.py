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
        context: The context of the item.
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
        PROJECT: [`create_project`][dsp_vre._project.operations.create_project] writes the project.
        LEGAL_SETTINGS: [`set_legal_settings`][dsp_vre._project.operations.set_legal_settings] writes the legal
            settings.
        CONTROLLED_VOCABULARIES:
            [`add_controlled_vocabulary`][dsp_vre._controlled_vocabularies.operations.add_controlled_vocabulary] writes
            the controlled vocabularies.
        GROUPS: [`add_group`][dsp_vre._permissions.operations.add_group] writes the custom groups.
        USERS: [`add_user`][dsp_vre._permissions.operations.add_user] writes the users.
        MEMBERSHIPS: [`add_membership`][dsp_vre._permissions.operations.add_membership] writes the memberships.
        DATA_MODELS: [`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes the data models.
        CLASSES: [`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes the classes.
        PROPERTIES: [`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes the properties.
        CARDINALITIES: [`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes the cardinalities of the
            classes.
        PERMISSIONS: [`set_permission_settings`][dsp_vre._permissions.operations.set_permission_settings] or
            [`add_data_model`][dsp_vre._data_model.operations.add_data_model] writes default permissions.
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
    [`ItemDone`][dsp_vre._models.results.ItemDone].

    Attributes:
        step: The step.
    """

    step: ProgressStep


type ProgressEvent = StepStarted | ItemDone | StepFinished


@dataclass(frozen=True, kw_only=True)
class Success:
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
    """

    created: tuple[CreatedItem, ...] = ()
    updated: tuple[UpdatedItem, ...] = ()
    skipped: tuple[SkippedItem, ...] = ()
    failed: tuple[ProblemDetails, ...]


@dataclass(frozen=True, kw_only=True)
class Failure:
    """
    Nothing was written. Invalid input, bad credentials or a rejection by the server.

    Attributes:
        problems: The problems that stopped the run.
    """

    problems: tuple[ProblemDetails, ...]


type Result = Success | PartialSuccess | Failure
"""The result of an operation."""
