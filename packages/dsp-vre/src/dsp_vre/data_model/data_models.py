"""Data models with their classes and properties: the factory and the operation. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.existing import project_iri
from dsp_vre._create.existing import read_data_models
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import input_problems
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem
from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.models._type_check import type_error
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.names import DataModelNames
from dsp_vre.models.results import Failure
from dsp_vre.models.results import Success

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
    iri = project_iri(session, shortcode)
    if isinstance(iri, Failure):
        return iri
    try:
        existing = read_data_models(session, shortcode)
    except SERVER_ERRORS as error:
        return Failure(problems=(server_problem(error, session.server),))
    if problems := input_problems(project_input, existing):
        return Failure(problems=problems)
    if dry_run:
        return Success()
    ctx = writes.WriteContext(
        session=session,
        project_iri=iri,
        project_input=project_input,
        existing=existing,
        send=on_progress or ignore_event,
    )
    done: list[StepResult] = []
    try:
        for step in writes.data_model_items(ctx):
            done.append(step)
    except SERVER_ERRORS as error:
        done.append(StepResult(failed=(server_problem(error, session.server),)))
    return to_result(done)
