"""Factories of the names of classes and properties."""

from __future__ import annotations

from dsp_vre._models.names import ClassName
from dsp_vre._models.names import DataModelNames
from dsp_vre._models.names import PropertyName


def names(data_model: str) -> DataModelNames:
    """
    Build the short names of one data model: `names("biblio").cls("Book")` equals
    [`class_name(data_model="biblio", name="Book")`][dsp_vre.vre_data_model.class_name].

    Args:
        data_model: The name of the data model that each name gets.

    Returns:
        The names with the bound data model.
    """
    return DataModelNames(data_model=data_model)


def class_name(*, data_model: str, name: str) -> ClassName:
    """
    Build the name of a class. See [`ClassName`][dsp_vre.vre_data_model.ClassName] for the rules of a name.

    Args:
        data_model: The name of the data model.
        name: The name of the class in its data model.

    Returns:
        The name of the class.
    """
    return ClassName(data_model=data_model, name=name)


def property_name(*, data_model: str, name: str) -> PropertyName:
    """
    Build the name of a property. See [`PropertyName`][dsp_vre.vre_data_model.PropertyName] for the rules of a name.

    Args:
        data_model: The name of the data model.
        name: The name of the property in its data model.

    Returns:
        The name of the property.
    """
    return PropertyName(data_model=data_model, name=name)
