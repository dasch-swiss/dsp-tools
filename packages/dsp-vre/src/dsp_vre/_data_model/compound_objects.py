"""Compound objects: an image class that is part of a plain class, and its custom properties."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._data_model.models.classes import PartOf
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._sequences import to_tuple

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._models.refs import ExternalIri
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label


def part_of(
    *,
    target: ClassName,
    is_part_of: IsPartOfProperty | None = None,
    seqnum: SeqnumProperty | None = None,
) -> PartOf:
    """
    Build the `part_of` of an image class. Without custom properties, it uses the ones of `knora-api`.

    Args:
        target: The class of the compound object.
        is_part_of: The custom link of the image to its compound object.
        seqnum: The custom property for the position of the image in its compound object.

    Returns:
        The `part_of`.
    """
    return PartOf(target=target, is_part_of=is_part_of, seqnum=seqnum)


def is_part_of_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> IsPartOfProperty:
    """
    Build a custom link of an image to its compound object, with your own name.
    Use it only in `part_of`, not as a standalone property.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property.
    """
    return IsPartOfProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def seqnum_property(
    name: PropertyName,
    /,
    *,
    label: Label,
    comment: Comment | None = None,
    external_mappings: Sequence[ExternalIri] = (),
    visibility: Visibility = Visibility.PUBLIC,
) -> SeqnumProperty:
    """
    Build a custom property for the order of the images in their compound object, with your own name.
    Use it only in `part_of`, not as a standalone property.

    Args:
        name: The name of the property in its data model.
        label: The label of the property.
        comment: The comment of the property.
        external_mappings: The IRIs of properties outside DSP that match the property.
        visibility: Who can see the values of the property.

    Returns:
        The property.
    """
    return SeqnumProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )
