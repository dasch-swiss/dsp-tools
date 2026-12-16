"""Data models: their factory."""

from __future__ import annotations

from dsp_vre._data_model.models.data_model import DataModel
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import DataModelNames


def data_model(
    names: DataModelNames,
    /,
    *,
    label: str,
    comment: str | None = None,
) -> DataModel:
    """Build a data model. `names` binds its name, for example `names("biblio")`."""
    if error := type_error(names, DataModelNames, "names"):
        raise TypeError(error)
    return DataModel(name=names.data_model, label=label, comment=comment)
