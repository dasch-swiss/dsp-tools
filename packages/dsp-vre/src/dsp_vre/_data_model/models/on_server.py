"""The data models on the server, which the writes into them need."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import replace
from typing import TYPE_CHECKING

from dsp_vre._constants import KNORA_API_NAME
from dsp_vre._models.contexts import CardinalityContext
from dsp_vre._models.contexts import DataModelContext
from dsp_vre._models.names import ClassName
from dsp_vre._models.names import PropertyName

if TYPE_CHECKING:
    from collections.abc import Mapping

    from rdflib import Literal

    from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
    from dsp_vre._core.models.results import Created
    from dsp_vre._core.models.results import Written
    from dsp_vre._data_model.models.visibility import VisibilityTarget
    from dsp_vre._models.complete_input import ExistingItems
    from dsp_vre._models.contexts import Context
    from dsp_vre._project.models.handle import ProjectHandle


@dataclass(frozen=True, kw_only=True)
class DataModelVersion:
    """
    The known value of one data model. The server accepts a write into the data model only with the date of its last
    change, and the answer to the write holds the next date. Thus each version is good for one write.
    `server`, `shortcode` and `data_model` say where the date is valid.
    """

    server: str
    shortcode: str
    data_model: str
    last_modification_date: Literal


@dataclass(frozen=True, kw_only=True)
class InDataModel[A: Created | Written]:
    """The success of one write into a data model, and the version for the next write."""

    done: A
    version: DataModelVersion


@dataclass(frozen=True, kw_only=True)
class DataModelsOnServer:
    """
    All data models of the project. `positions` holds the display position of each own property of each class.
    An inherited property is not in it.
    """

    project: ProjectHandle
    items: ExistingItems
    versions: Mapping[str, DataModelVersion]
    positions: Mapping[ClassName, Mapping[PropertyName, int]]

    def has(self, item: Context) -> bool:
        """If the item is on the server. The built-in properties of `knora-api` always are."""
        match item:
            case DataModelContext():
                return item.data_model in self.items.data_models
            case ClassName():
                return item in self.positions
            case PropertyName():
                return item.data_model == KNORA_API_NAME or item in self.items.properties
            case CardinalityContext():
                return item.property_name in self.positions.get(item.class_name, {})
            case _:
                return False

    def next_position(self, class_name: ClassName) -> int:
        """The position after all own properties of the class."""
        return max(self.positions.get(class_name, {}).values(), default=-1) + 1


@dataclass(frozen=True, kw_only=True)
class ProjectOnServer:
    """
    What the plan of the operation needs. `vocabularies` is empty if no property of the input refers to one.
    `visibilities` is empty if the user cannot read them. `can_write` is `False` then: as of December 2026, DSP-API
    needs the same right for this read and for each write of the plan.
    """

    data_models: DataModelsOnServer
    vocabularies: Mapping[str, ControlledVocabularyHandle]
    visibilities: Mapping[VisibilityTarget, frozenset[tuple[str, str]]]
    can_write: bool

    @property
    def items(self) -> ExistingItems:
        return replace(self.data_models.items, controlled_vocabularies=frozenset(self.vocabularies))
