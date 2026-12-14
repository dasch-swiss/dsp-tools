"""Compound objects: an image class that is part of a plain class, and its custom properties."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._sequences import to_tuple
from dsp_vre.data_model.models.classes import PartOf
from dsp_vre.data_model.models.properties import IsPartOfProperty
from dsp_vre.data_model.models.properties import SeqnumProperty
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import PropertyName
    from dsp_vre.models.refs import ExternalIri
    from dsp_vre.models.texts import Comment
    from dsp_vre.models.texts import Label


def part_of(
    *,
    target: ClassName,
    is_part_of: IsPartOfProperty | None = None,
    seqnum: SeqnumProperty | None = None,
) -> PartOf:
    """Build the `part_of` of an image class. Without custom properties, it uses the ones of `knora-api`."""
    return PartOf(target=target, is_part_of=is_part_of, seqnum=seqnum)


def is_part_of(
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
    """
    return IsPartOfProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )


def seqnum(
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
    """
    return SeqnumProperty(
        name=name,
        label=label,
        comment=comment,
        external_mappings=to_tuple(external_mappings, "external_mappings"),
        visibility=visibility,
    )
