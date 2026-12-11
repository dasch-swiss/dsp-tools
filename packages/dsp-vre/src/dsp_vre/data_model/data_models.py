"""Data models: their factory."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.models._type_check import type_error
from dsp_vre.models.names import DataModelNames

if TYPE_CHECKING:
    pass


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
