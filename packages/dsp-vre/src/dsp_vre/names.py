"""Factories of the names of classes and properties."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import DataModelNames
    from dsp_vre.models.names import PropertyName


def names(data_model: str) -> DataModelNames:
    """Bind the name of a data model for short names."""
    raise NotImplementedError


def class_name(*, data_model: str, name: str) -> ClassName:
    """Build the name of a class."""
    raise NotImplementedError


def property_name(*, data_model: str, name: str) -> PropertyName:
    """Build the name of a property."""
    raise NotImplementedError
