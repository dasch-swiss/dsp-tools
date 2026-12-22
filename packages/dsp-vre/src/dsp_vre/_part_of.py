"""What `part_of` adds to a data model, for the check of the complete input and for the writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._constants import KNORA_API_NAME
from dsp_vre._data_model.models.cardinality import Cardinality
from dsp_vre._data_model.models.cardinality import CardinalityNumber
from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._models.names import PropertyName

if TYPE_CHECKING:
    from collections.abc import Iterable

    from dsp_vre._data_model.models.classes import PartOf
    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.properties import IsPartOfProperty
    from dsp_vre._data_model.models.properties import SeqnumProperty
    from dsp_vre._models.names import ClassName

DEFAULT_IS_PART_OF = PropertyName(data_model=KNORA_API_NAME, name="isPartOf")
DEFAULT_SEQNUM = PropertyName(data_model=KNORA_API_NAME, name="seqnum")


def custom_properties(classes: Iterable[ResourceClass]) -> tuple[IsPartOfProperty | SeqnumProperty, ...]:
    """The custom properties of `part_of`. Two parts can share one property: it occurs once."""
    found = (prop for part_of in _parts_of(classes) for prop in part_of.custom_properties())
    return tuple(dict.fromkeys(found))


def is_part_of_targets(classes: Iterable[ResourceClass]) -> dict[IsPartOfProperty, tuple[ClassName, ...]]:
    """The targets of each custom `is_part_of` property, each target once, in the order of the classes."""
    targets: dict[IsPartOfProperty, dict[ClassName, None]] = {}
    for part_of in _parts_of(classes):
        if part_of.is_part_of is not None:
            targets.setdefault(part_of.is_part_of, {})[part_of.target] = None
    return {prop: tuple(found) for prop, found in targets.items()}


def part_of_cardinalities(cls: ResourceClass) -> tuple[Cardinality, ...]:
    """The two cardinalities that `part_of` adds to the class. They are always `ONE`."""
    if not isinstance(cls, ImageClass) or cls.part_of is None:
        return ()
    is_part_of, seqnum = cls.part_of.is_part_of, cls.part_of.seqnum
    names = (
        DEFAULT_IS_PART_OF if is_part_of is None else is_part_of.name,
        DEFAULT_SEQNUM if seqnum is None else seqnum.name,
    )
    return tuple(Cardinality(property_name=x, cardinality=CardinalityNumber.ONE) for x in names)


def _parts_of(classes: Iterable[ResourceClass]) -> tuple[PartOf, ...]:
    return tuple(cls.part_of for cls in classes if isinstance(cls, ImageClass) and cls.part_of is not None)
