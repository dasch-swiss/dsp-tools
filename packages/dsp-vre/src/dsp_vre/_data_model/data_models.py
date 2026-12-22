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
    """
    Build a data model.

    Args:
        names: The names that bind the name of the data model, for example
            [`names("biblio")`][dsp_vre.vre_data_model.names].
        label: The label of the data model, a text in one language.
            Unlike the label of a class, it is not a [`vre_texts.label`][dsp_vre.vre_texts.label].
        comment: The comment of the data model, a text in one language.

    Returns:
        The data model. Give it to
        [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] in `data_models`.

    Raises:
        TypeError: If `names` is not a [`DataModelNames`][dsp_vre.vre_data_model.DataModelNames].
    """
    if error := type_error(names, DataModelNames, "names"):
        raise TypeError(error)
    return DataModel(name=names.data_model, label=label, comment=comment)
