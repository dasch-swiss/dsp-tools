"""Factories of the names of classes and properties."""

from __future__ import annotations

from dsp_vre._models.names import ClassName
from dsp_vre._models.names import DataModelNames
from dsp_vre._models.names import PropertyName


def names(data_model: str) -> DataModelNames:
    """
    Bind the name of a data model for short names.

    Args:
        data_model: The name of the data model.

    Returns:
        The names with the bound data model.
    """
    return DataModelNames(data_model=data_model)


def class_name(*, data_model: str, name: str) -> ClassName:
    """
    Build the name of a class.

    Args:
        data_model: The name of the data model.
        name: The name of the class in its data model.

    Returns:
        The name of the class.
    """
    return ClassName(data_model=data_model, name=name)


def property_name(*, data_model: str, name: str) -> PropertyName:
    """
    Build the name of a property.

    Args:
        data_model: The name of the data model.
        name: The name of the property in its data model.

    Returns:
        The name of the property.
    """
    return PropertyName(data_model=data_model, name=name)
