"""Data models with their classes and properties: the factory and the operation. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.operation import write_to_project
from dsp_vre._sequences import to_tuple
from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.models._type_check import type_error
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.names import DataModelNames

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.results import ProgressEvent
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


def add_data_model(  # one parameter for each kind of item, and the options
    session: Session,
    *,
    shortcode: str,
    data_models: DataModel | Sequence[DataModel] = (),
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
    dry_run: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> Result:
    """
    Add data models, classes and properties to the project. The project must exist.

    A class or a property can be in a new data model or in one on the server.
    Validates the input together with the data models and controlled vocabularies on the server first.
    `dry_run=True` only validates and writes nothing.
    An item whose name is on the server exists: the result reports it as skipped.
    Writes the default permissions of the new private classes and properties, and of the files of the new classes.
    """
    models = (data_models,) if isinstance(data_models, DataModel) else to_tuple(data_models, "data_models")
    project_input = ProjectInput(
        shortcode=shortcode,
        data_models=models,
        classes=to_tuple(classes, "classes"),
        properties=to_tuple(properties, "properties"),
    )
    return write_to_project(session, project_input, writes.data_model_items, on_progress, dry_run=dry_run)
