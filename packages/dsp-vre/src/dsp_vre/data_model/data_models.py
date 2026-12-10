"""Data models with their classes and properties: the factory and the operation. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.models._type_check import type_error
from dsp_vre.models.names import DataModelNames

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session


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


def add_data_model(
    session: Session,
    *,
    shortcode: str,
    data_models: DataModel | Sequence[DataModel] = (),
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
) -> Result:
    """
    Add data models, classes and properties to the project.

    A class or a property can be in a new data model or in one on the server.
    Validates the input together with the data models on the server first.
    """
    raise NotImplementedError
