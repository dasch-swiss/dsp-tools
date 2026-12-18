"""Factories for cardinalities. Each factory sets the cardinality number."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._data_model.models.cardinality import Cardinality
from dsp_vre._data_model.models.cardinality import CardinalityNumber
from dsp_vre._permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from dsp_vre._models.names import PropertyName


def zero_or_one_cardinality(prop: PropertyName, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """
    The class has zero or one value of the property.

    Args:
        prop: The property that the class has values of.
        visibility: Who can see the values of the property on the class.
            [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.

    Returns:
        The cardinality. Give it to the class in `cardinalities`.
    """
    return Cardinality(property_name=prop, cardinality=CardinalityNumber.ZERO_OR_ONE, visibility=visibility)


def one_cardinality(prop: PropertyName, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """
    The class has exactly one value of the property.

    Args:
        prop: The property that the class has values of.
        visibility: Who can see the values of the property on the class.
            [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.

    Returns:
        The cardinality. Give it to the class in `cardinalities`.
    """
    return Cardinality(property_name=prop, cardinality=CardinalityNumber.ONE, visibility=visibility)


def zero_or_more_cardinality(prop: PropertyName, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """
    The class has any number of values of the property.

    Args:
        prop: The property that the class has values of.
        visibility: Who can see the values of the property on the class.
            [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.

    Returns:
        The cardinality. Give it to the class in `cardinalities`.
    """
    return Cardinality(property_name=prop, cardinality=CardinalityNumber.ZERO_OR_MORE, visibility=visibility)


def one_or_more_cardinality(prop: PropertyName, *, visibility: Visibility = Visibility.PUBLIC) -> Cardinality:
    """
    The class has one or more values of the property.

    Args:
        prop: The property that the class has values of.
        visibility: Who can see the values of the property on the class.
            [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.

    Returns:
        The cardinality. Give it to the class in `cardinalities`.
    """
    return Cardinality(property_name=prop, cardinality=CardinalityNumber.ONE_OR_MORE, visibility=visibility)
