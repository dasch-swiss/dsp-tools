"""
One operation writes the data models, the classes, the properties and the cardinalities together.
Write the controlled vocabularies first: a property can refer to them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dsp_vre._create import writes
from dsp_vre._create.existing import read_data_models
from dsp_vre._create.existing import read_project_iri
from dsp_vre._create.models.steps import StepResult
from dsp_vre._create.models.steps import WriteContext
from dsp_vre._create.progress import ignore_event
from dsp_vre._create.to_result import to_result
from dsp_vre._create.validation import input_problems
from dsp_vre._data_model.models.data_model import DataModel
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.results import SummaryFailure
from dsp_vre._models.results import SummarySuccess
from dsp_vre._sequences import to_tuple
from dsp_vre._server_errors import SERVER_ERRORS
from dsp_vre._server_errors import server_problem

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence

    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._models.results import ProgressEvent
    from dsp_vre._models.results import SummaryResult
    from dsp_vre._models.session import Session


def add_data_model(  # one parameter for each kind of item, and the options
    session: Session,
    *,
    shortcode: str,
    data_models: DataModel | Sequence[DataModel] = (),
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
    dry_run: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
) -> SummaryResult:
    """
    Add data models, classes and properties to the project. The project must exist.

    A class or a property can be in a new data model or in one on the server.
    Each name that an item refers to must be in the input or on the server.
    Add the controlled vocabularies first: a property refers only to a controlled vocabulary on the server.

    An item exists if an item of the same kind in the project has its name.
    A class that exists gets no new cardinalities, also for new properties.
    Only new classes and properties get their visibility. An item that exists keeps its visibility.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project.
        data_models: The data models to add. One data model without a list is also valid.
        classes: The classes to add.
        properties: The properties to add.
        dry_run: `True` validates the input against the server and writes nothing.
        on_progress: A function that gets each progress event. `None` sends no events.

    Returns:
        The result of the run.
    """
    models = (data_models,) if isinstance(data_models, DataModel) else to_tuple(data_models, "data_models")
    project_input = ProjectInput(
        shortcode=shortcode,
        data_models=models,
        classes=to_tuple(classes, "classes"),
        properties=to_tuple(properties, "properties"),
    )
    iri = read_project_iri(session, shortcode)
    if isinstance(iri, SummaryFailure):
        return iri
    try:
        existing = read_data_models(session, shortcode)
    except SERVER_ERRORS as error:
        return SummaryFailure(problems=(server_problem(error, session.server),))
    if problems := input_problems(project_input, existing):
        return SummaryFailure(problems=problems)
    if dry_run:
        return SummarySuccess()
    ctx = WriteContext(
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
