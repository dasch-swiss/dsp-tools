"""Checks across objects. They run on the complete input, before the first write to the server."""

from dsp_vre.data_model.models import DataModel
from dsp_vre.data_model.models import PlainClass
from dsp_vre.data_model.models import PropertyRef
from dsp_vre.validation.validation_results import Problem


def validate_data_model(model: DataModel) -> tuple[Problem, ...]:
    """Collect all problems of the data model. The action raises one exception with all of them, and writes nothing."""
    class_problems = tuple(p for cls in model.classes if isinstance(cls, PlainClass) for p in cls.validate())
    return class_problems + _unknown_properties(model)


def _unknown_properties(model: DataModel) -> tuple[Problem, ...]:
    known = {PropertyRef(data_model=model.name, name=p.name) for p in model.properties}
    return tuple(
        Problem(field=f"{cls.name}.cardinalities", message=f"Property {c.property.name!r} is not in the data model.")
        for cls in model.classes
        for c in cls.cardinalities
        if c.property not in known
    )
