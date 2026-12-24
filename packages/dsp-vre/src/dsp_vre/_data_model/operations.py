"""
One operation writes the data models, the classes, the properties, the cardinalities and the visibilities together.
Another one does the same checks and writes nothing. Both use the plan of `_read_and_plan`.
Write the controlled vocabularies first: a property can refer to them.
"""

from __future__ import annotations

from itertools import count
from typing import TYPE_CHECKING

from dsp_vre._controlled_vocabularies.primitives import read_controlled_vocabularies
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import RequiredRole
from dsp_vre._core.models.problems import VisibilityMismatch
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import depth_first
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.validation import invalid_input
from dsp_vre._data_model.models.data_model import DataModel
from dsp_vre._data_model.models.definitions import CardinalityDefinition
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.models.definitions import PropertyDefinition
from dsp_vre._data_model.models.on_server import DataModelVersion
from dsp_vre._data_model.models.on_server import ProjectOnServer
from dsp_vre._data_model.models.planned_write import PlannedWrite
from dsp_vre._data_model.models.preview import DataModelPreview
from dsp_vre._data_model.models.properties import ControlledVocabularyProperty
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.visibility import VisibilityDefinition
from dsp_vre._data_model.primitives import cardinalities as cardinality_primitives
from dsp_vre._data_model.primitives import classes as class_primitives
from dsp_vre._data_model.primitives import data_models as data_model_primitives
from dsp_vre._data_model.primitives import properties as property_primitives
from dsp_vre._data_model.primitives import visibilities as visibility_primitives
from dsp_vre._data_model.validation import input_problems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.contexts import DataModelContext
from dsp_vre._models.contexts import ProjectContext
from dsp_vre._part_of import custom_properties
from dsp_vre._part_of import is_part_of_targets
from dsp_vre._part_of import part_of_cardinalities
from dsp_vre._sequences import to_tuple
from dsp_vre._serialisation.models.project_iris import ProjectIris

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Iterator
    from collections.abc import Sequence
    from typing import Never

    from dsp_vre._core.models.problems import AlreadyExists
    from dsp_vre._core.models.problems import InvalidInput
    from dsp_vre._core.models.problems import NotFound
    from dsp_vre._core.models.problems import Stopped
    from dsp_vre._core.models.report import Progress
    from dsp_vre._core.models.report import Report
    from dsp_vre._core.models.results import Created
    from dsp_vre._core.models.results import Result
    from dsp_vre._core.models.results import Written
    from dsp_vre._core.models.step import KnownValues
    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.on_server import InDataModel
    from dsp_vre._data_model.models.problems import DataModelProblem
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._data_model.models.properties import SeqnumProperty
    from dsp_vre._models.session import Session

    type _Step = Step[Created | Written | Existing, DataModelProblem]
    type _Outcome = Result[Created | Written | Existing, DataModelProblem]


def create_or_skip_data_model(
    session: Session,
    shortcode: str,
    *,
    data_models: Sequence[DataModel] = (),
    properties: Sequence[Property] = (),
    classes: Sequence[ResourceClass] = (),
    on_progress: Callable[[Progress[Created | Written | Existing, DataModelProblem]], None] | None = None,
) -> Result[
    Report[Created | Written | Existing, DataModelProblem],
    InvalidInput | NotFound | Stopped[Created | Written | Existing, DataModelProblem],
]:
    """
    Create data models, classes and properties in the project, and give the classes their cardinalities.
    The project must exist. Needs a project admin or a system admin.

    A class or a property can be in a new data model or in one on the server.
    Each name that an item refers to must be in the input or on the server.
    Create the controlled vocabularies first: a property refers only to a controlled vocabulary on the server.

    Each write has one entry in the report:

    - A data model, a class or a property exists if an item of the same kind in the project has its name.
      Its entry is then [`Existing`][dsp_vre.vre_results.Existing].
    - A cardinality has its own entry. It exists if the class has the property. A class that exists gets its missing
      cardinalities, after the ones that it has.
    - The two cardinalities and the custom properties of [`part_of(target=...)`][dsp_vre.vre_data_model.part_of] also
      have their own entries.
    - The visibility of a private class, of a private property and of the files of a class has its own entry.
      A private item that exists also gets a missing visibility. It applies only to the data that you create later.

    The operation does not change an item that exists, and compares only its visibility with the input. If the server
    has another visibility, the problem is [`VisibilityMismatch`][dsp_vre.vre_results.VisibilityMismatch].
    For a public item, the operation does this check only if the user can read the visibilities, as a project admin can.
    The operation does not find a visibility that the server has for the files of all classes together.
    The operation does not compare the label, the comment, the super-classes, the type of value and the number of a
    cardinality. It does not report or remove the items that only the server has.

    The operation writes each item after the items that it needs. If an item fails, only the items that need the item
    are [`NotAttempted`][dsp_vre.vre_results.NotAttempted]. For example, a failed property blocks only its
    cardinalities. A failed visibility blocks nothing.
    If another client changes a data model at the same time, a write can fail with
    [`Conflict`][dsp_vre.vre_results.Conflict]. Then call the operation again.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        data_models: The data models to create.
        properties: The properties to create.
        classes: The classes to create, with their cardinalities.
        on_progress: A function that gets one event for each entry of the report. `None` sends no events.

    Returns:
        A report with one entry for each write. The `item` of the entry of a cardinality is the class.
        The `item` of the entry of a visibility is the class or the property.
    """
    context = ProjectContext(shortcode=shortcode)
    planned = _read_and_plan(session, context, data_models=data_models, properties=properties, classes=classes)
    if isinstance(planned, Failure):
        return planned
    on_server, writes = planned.value
    return run_steps(context, [_step(session, on_server, x) for x in writes], on_progress=on_progress)


def validate_data_model(
    session: Session,
    shortcode: str,
    *,
    data_models: Sequence[DataModel] = (),
    properties: Sequence[Property] = (),
    classes: Sequence[ResourceClass] = (),
) -> Result[DataModelPreview, InvalidInput | NotFound | Stopped[Never, Never]]:
    """
    Check data models, classes and properties against the server, and write nothing.
    The project must exist. Each user can call it.

    The function does each check that [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model]
    does before its first write. For the same input, both return the same
    [`InvalidInput`][dsp_vre.vre_results.InvalidInput] or [`NotFound`][dsp_vre.vre_results.NotFound].
    A property refers only to a controlled vocabulary on the server, thus create the controlled vocabularies before.

    If the input is valid, the preview tells what
    [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] would do for this user.
    The preview can hold problems: `expect()` then raises the exception of the first one.
    To read all problems, take the preview from the `value` of the [`Success`][dsp_vre.vre_results.Success].

    A valid input does not mean that each write succeeds. The function cannot find these problems:

    - The server does not accept an item, for example a property whose super-property has another type of value.
      The problem of the write is [`Rejected`][dsp_vre.vre_results.Rejected].
    - Another client changes the project after the check.
    - An item has another visibility on the server, but the user cannot read the visibilities.
      Only a project admin or a system admin can read them.
    - The server has a visibility for the files of all classes together.
    - An item exists on the server, but it differs from the input in a part that
      [`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model] does not compare.

    Args:
        session: The session from [`connect`][dsp_vre.vre_session.connect].
        shortcode: The shortcode of the project. If no project has the shortcode, the problem is
            [`NotFound`][dsp_vre.vre_results.NotFound].
        data_models: The data models to check.
        properties: The properties to check.
        classes: The classes to check, with their cardinalities.

    Returns:
        The preview of the run. If the server gives no useful answer, the problem is
        [`Stopped`][dsp_vre.vre_results.Stopped] with an empty report.
    """
    context = ProjectContext(shortcode=shortcode)
    planned = _read_and_plan(session, context, data_models=data_models, properties=properties, classes=classes)
    if isinstance(planned, Failure):
        return planned
    on_server, writes = planned.value
    ordered = depth_first(writes)
    missing = tuple(x.context for x in ordered if x.known is None)
    missing_right = MissingRight(context=context, needs=RequiredRole.PROJECT_ADMIN)
    return Success(
        DataModelPreview(
            missing=missing,
            existing=tuple(x.context for x in ordered if isinstance(x.known, Success)),
            problems=(
                *((missing_right,) if missing and not on_server.can_write else ()),
                *(x.known.problem for x in ordered if isinstance(x.known, Failure)),
            ),
        )
    )


def _read_and_plan(
    session: Session,
    context: ProjectContext,
    *,
    data_models: Sequence[DataModel],
    properties: Sequence[Property],
    classes: Sequence[ResourceClass],
) -> Result[tuple[ProjectOnServer, list[PlannedWrite]], InvalidInput | NotFound | Stopped[Never, Never]]:
    """All that comes before the first write: the read of the project, the check of the input and the plan."""
    project_input = ProjectInput(
        shortcode=context.shortcode,
        data_models=to_tuple(data_models, "data_models"),
        classes=to_tuple(classes, "classes"),
        properties=to_tuple(properties, "properties"),
    )
    on_server = read_or_stop(context, lambda: _read_project_on_server(session, project_input))
    if isinstance(on_server, Failure):
        return on_server
    if invalid := invalid_input(context, input_problems(project_input, on_server.value.items)):
        return invalid
    return Success((on_server.value, list(_planned_writes(on_server.value, project_input))))


def _read_project_on_server(session: Session, project_input: ProjectInput) -> Result[ProjectOnServer, NotFound]:
    shortcode = project_input.shortcode
    data_models = data_model_primitives.read_data_models(session, shortcode)
    if isinstance(data_models, Failure):
        return data_models
    vocabularies = {}
    if any(isinstance(x, ControlledVocabularyProperty) for x in project_input.properties):
        found = read_controlled_vocabularies(session, shortcode)
        if isinstance(found, Failure):
            return found
        vocabularies = found.value
    visibilities = visibility_primitives.read_visibilities(session, shortcode, project=data_models.value.project)
    return Success(
        ProjectOnServer(
            data_models=data_models.value,
            vocabularies=vocabularies,
            visibilities=visibilities.value if isinstance(visibilities, Success) else {},
            can_write=isinstance(visibilities, Success),
        )
    )


def _planned_writes(on_server: ProjectOnServer, project_input: ProjectInput) -> Iterator[PlannedWrite]:
    """
    The visibilities are first, so that each one runs directly after its item and before the items that need the item.
    """
    part_properties = custom_properties(project_input.classes)
    for definition in _visibility_definitions(project_input.classes, (*project_input.properties, *part_properties)):
        yield from _planned_visibility(on_server, definition)
    for data_model in project_input.data_models:
        yield _planned_data_model(on_server, data_model)
    for cls in project_input.classes:
        yield _planned_item(on_server, ClassDefinition.from_class(cls))
    for prop in project_input.properties:
        yield _planned_item(on_server, PropertyDefinition.from_property(prop))
    targets = is_part_of_targets(project_input.classes)
    for part_property in part_properties:
        target = targets[part_property][0] if isinstance(part_property, IsPartOfProperty) else None
        yield _planned_item(on_server, PropertyDefinition.from_part_property(part_property, target=target))
    for cls in project_input.classes:
        yield from _planned_cardinalities(on_server, cls)


def _visibility_definitions(
    classes: Sequence[ResourceClass], properties: Sequence[Property | IsPartOfProperty | SeqnumProperty]
) -> Iterator[VisibilityDefinition]:
    for cls in classes:
        yield VisibilityDefinition.from_class(cls)
        if files := VisibilityDefinition.from_files(cls):
            yield files
    for prop in properties:
        yield VisibilityDefinition.from_property(prop)


def _planned_data_model(on_server: ProjectOnServer, data_model: DataModel) -> PlannedWrite:
    context = data_model.as_context()
    existing = Existing(context=context, iri=_iris(on_server).data_model(data_model.name))
    known = Success(existing) if on_server.data_models.has(context) else None
    return PlannedWrite(definition=data_model, item=context, known=known)


def _planned_item(on_server: ProjectOnServer, definition: ClassDefinition | PropertyDefinition) -> PlannedWrite:
    context, data_model = definition.name, DataModelContext(data_model=definition.data_model)
    if on_server.data_models.has(context):
        existing = Existing(context=context, iri=_iris(on_server).name(context))
        return PlannedWrite(definition=definition, item=context, needs=(data_model,), known=Success(existing))
    return PlannedWrite(definition=definition, item=context, needs=(data_model, *definition.references))


def _planned_cardinalities(on_server: ProjectOnServer, cls: ResourceClass) -> Iterator[PlannedWrite]:
    """
    The display order is the order of the input, and the properties of `part_of` come last.
    If the class exists, its missing properties come after the ones that it has.
    """
    positions = count(on_server.data_models.next_position(cls.name))
    data_model = DataModelContext(data_model=cls.name.data_model)
    for cardinality in (*cls.cardinalities, *part_of_cardinalities(cls)):
        definition = CardinalityDefinition.from_cardinality(cardinality, class_name=cls.name)
        if on_server.data_models.has(definition.as_context()):
            known = Success(Existing(context=definition.as_context()))
            yield PlannedWrite(definition=definition, item=cls.name, needs=(cls.name,), known=known)
        else:
            needs = (data_model, *definition.references)
            yield PlannedWrite(definition=definition, item=cls.name, needs=needs, position=next(positions))


def _planned_visibility(on_server: ProjectOnServer, definition: VisibilityDefinition) -> Iterator[PlannedWrite]:
    """No write for a public item, except if the server has another visibility for the item."""
    grants = on_server.visibilities.get(definition.target)
    is_same = grants is not None and definition.has_grants(grants)
    if definition.is_public and (grants is None or is_same):
        return
    context = definition.as_context()
    known: Success[Existing] | Failure[VisibilityMismatch] | None = None
    if is_same:
        known = Success(Existing(context=context))
    elif grants is not None:
        known = Failure(VisibilityMismatch(context=context))
    yield PlannedWrite(definition=definition, item=definition.item, needs=(definition.item,), known=known)


def _step(session: Session, on_server: ProjectOnServer, planned: PlannedWrite) -> _Step:
    def run(known_values: KnownValues) -> _Outcome:
        if planned.known is None:
            return _write(session, on_server, planned, known_values)
        if isinstance(planned.definition, DataModel):
            if version := on_server.data_models.versions.get(planned.definition.name):
                known_values.keep(planned.context, version)
        return planned.known

    return Step(context=planned.context, item=planned.item, run=run, needs=planned.needs)


def _write(session: Session, on_server: ProjectOnServer, planned: PlannedWrite, known_values: KnownValues) -> _Outcome:
    project, definition = on_server.data_models.project, planned.definition
    shortcode = project.shortcode
    if isinstance(definition, VisibilityDefinition):
        return skip_existing(visibility_primitives.add_visibility(session, shortcode, definition, project=project))
    if isinstance(definition, DataModel):
        created = data_model_primitives.create_data_model(session, shortcode, definition, project=project)
        return _keep_version(known_values, definition.as_context(), created)
    data_model = DataModelContext(data_model=definition.data_model)
    version = known_values.get(data_model, DataModelVersion)
    result: Result[InDataModel[Created] | InDataModel[Written], AlreadyExists | DataModelProblem]
    match definition:
        case ClassDefinition():
            result = class_primitives.create_class(session, shortcode, definition, version=version, project=project)
        case PropertyDefinition():
            vocabulary = on_server.vocabularies.get(definition.controlled_vocabulary or "")
            result = property_primitives.create_property(
                session, shortcode, definition, version=version, project=project, vocabulary=vocabulary
            )
        case CardinalityDefinition():
            result = cardinality_primitives.add_cardinality(
                session, shortcode, definition, position=planned.position, version=version, project=project
            )
    return _keep_version(known_values, data_model, result)


def _keep_version(
    known_values: KnownValues,
    data_model: DataModelContext,
    result: Result[InDataModel[Created] | InDataModel[Written], AlreadyExists | DataModelProblem],
) -> _Outcome:
    """Keep the version for the next write. After a failure, the version is not known, and the next write reads it."""
    if isinstance(result, Failure):
        known_values.drop(data_model, DataModelVersion)
        return skip_existing(result)
    known_values.keep(data_model, result.value.version)
    return Success(result.value.done)


def _iris(on_server: ProjectOnServer) -> ProjectIris:
    project = on_server.data_models.project
    return ProjectIris(server=project.server, shortcode=project.shortcode)
