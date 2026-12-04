"""Factories for cardinalities. The short forms set the cardinality number."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre.data_model.models.cardinality import Cardinality
    from dsp_vre.data_model.models.cardinality import CardinalityNumber
    from dsp_vre.models.refs import PropertyRef


def cardinality(
    *,
    property: PropertyRef,  # noqa: A002  # the field name of `Cardinality`
    cardinality: CardinalityNumber,
    visibility: Visibility = Visibility.PUBLIC,
) -> Cardinality:
    """Build a cardinality."""
    raise NotImplementedError


def zero_or_one(prop: PropertyRef, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """The class has zero or one value of the property."""
    raise NotImplementedError


def one(prop: PropertyRef, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """The class has exactly one value of the property."""
    raise NotImplementedError


def zero_or_more(prop: PropertyRef, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """The class has any number of values of the property."""
    raise NotImplementedError


def one_or_more(prop: PropertyRef, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """The class has one or more values of the property."""
    raise NotImplementedError
