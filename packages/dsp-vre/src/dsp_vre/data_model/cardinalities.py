"""Factories that set the cardinality number of a `Cardinality`."""

from dsp_vre.data_model.models import Cardinality
from dsp_vre.data_model.models import CardinalityNumber
from dsp_vre.data_model.models import PropertyRef


def one(prop: PropertyRef) -> Cardinality:
    """The class has exactly one value of the property."""
    return Cardinality(property=prop, cardinality=CardinalityNumber.ONE)


def zero_or_more(prop: PropertyRef) -> Cardinality:
    """The class has any number of values of the property."""
    return Cardinality(property=prop, cardinality=CardinalityNumber.ZERO_OR_MORE)
