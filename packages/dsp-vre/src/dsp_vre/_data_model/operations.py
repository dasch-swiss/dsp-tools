"""
One operation writes the data models, the classes, the properties, the cardinalities and the visibilities together.
Write the controlled vocabularies first: a property can refer to them.
"""

from __future__ import annotations

from itertools import count
from typing import TYPE_CHECKING

from dsp_vre._controlled_vocabularies.primitives import read_controlled_vocabularies
from dsp_vre._core.models.problems import VisibilityMismatch
from dsp_vre._core.models.results import Existing
from dsp_vre._core.models.results import Failure
from dsp_vre._core.models.results import Success
from dsp_vre._core.models.step import Step
from dsp_vre._core.run import read_or_stop
from dsp_vre._core.run import run_steps
from dsp_vre._core.run import skip_existing
from dsp_vre._core.validation import invalid_input
from dsp_vre._data_model.models.definitions import CardinalityDefinition
from dsp_vre._data_model.models.definitions import ClassDefinition
from dsp_vre._data_model.models.definitions import PropertyDefinition
from dsp_vre._data_model.models.on_server import DataModelVersion
from dsp_vre._data_model.models.on_server import ProjectOnServer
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
    from dsp_vre._data_model.models.data_model import DataModel
    from dsp_vre._data_model.models.on_server import InDataModel
    from dsp_vre._data_model.models.problems import DataModelProblem
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._data_model.models.properties import SeqnumProperty
    from dsp_vre._models.contexts import Context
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
    project_input = ProjectInput(
        shortcode=shortcode,
        data_models=to_tuple(data_models, "data_models"),
        classes=to_tuple(classes, "classes"),
        properties=to_tuple(properties, "properties"),
    )
    context = ProjectContext(shortcode=shortcode)
    on_server = read_or_stop(context, lambda: _read_project_on_server(session, project_input))
    if isinstance(on_server, Failure):
        return on_server
    if invalid := invalid_input(context, input_problems(project_input, on_server.value.items)):
        return invalid
    steps = list(_steps(session, on_server.value, project_input))
    return run_steps(context, steps, on_progress=on_progress)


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
        )
    )


def _steps(session: Session, on_server: ProjectOnServer, project_input: ProjectInput) -> Iterator[_Step]:
    """
    The visibilities are first, so that each one runs directly after its item and before the items that need the item.
    """
    part_properties = custom_properties(project_input.classes)
    for definition in _visibility_definitions(project_input.classes, (*project_input.properties, *part_properties)):
        yield from _visibility_steps(session, on_server, definition)
    for data_model in project_input.data_models:
        yield _data_model_step(session, on_server, data_model)
    for cls in project_input.classes:
        yield _class_step(session, on_server, ClassDefinition.from_class(cls))
    for prop in project_input.properties:
        yield _property_step(session, on_server, PropertyDefinition.from_property(prop))
    targets = is_part_of_targets(project_input.classes)
    for part_property in part_properties:
        target = targets[part_property][0] if isinstance(part_property, IsPartOfProperty) else None
        yield _property_step(session, on_server, PropertyDefinition.from_part_property(part_property, target=target))
    for cls in project_input.classes:
        yield from _cardinality_steps(session, on_server, cls)


def _visibility_definitions(
    classes: Sequence[ResourceClass], properties: Sequence[Property | IsPartOfProperty | SeqnumProperty]
) -> Iterator[VisibilityDefinition]:
    for cls in classes:
        yield VisibilityDefinition.from_class(cls)
        if files := VisibilityDefinition.from_files(cls):
            yield files
    for prop in properties:
        yield VisibilityDefinition.from_property(prop)


def _data_model_step(session: Session, on_server: ProjectOnServer, data_model: DataModel) -> _Step:
    context, project = data_model.as_context(), on_server.data_models.project

    def create(known_values: KnownValues) -> _Outcome:
        if on_server.data_models.has(context):
            if version := on_server.data_models.versions.get(data_model.name):
                known_values.keep(context, version)
            return Success(Existing(context=context, iri=_iris(on_server).data_model(data_model.name)))
        result = data_model_primitives.create_data_model(session, project.shortcode, data_model, project=project)
        return _keep_version(known_values, context, result)

    return Step(context=context, item=context, run=create)


def _class_step(session: Session, on_server: ProjectOnServer, definition: ClassDefinition) -> _Step:
    context, project = definition.name, on_server.data_models.project
    data_model = DataModelContext(data_model=definition.data_model)
    if on_server.data_models.has(context):
        existing = Existing(context=context, iri=_iris(on_server).name(context))
        return _existing_step(existing, item=context, needs=data_model)

    def create(known_values: KnownValues) -> _Outcome:
        version = known_values.get(data_model, DataModelVersion)
        result = class_primitives.create_class(session, project.shortcode, definition, version=version, project=project)
        return _keep_version(known_values, data_model, result)

    return Step(context=context, item=context, run=create, needs=(data_model, *definition.references))


def _property_step(session: Session, on_server: ProjectOnServer, definition: PropertyDefinition) -> _Step:
    context, project = definition.name, on_server.data_models.project
    data_model = DataModelContext(data_model=definition.data_model)
    if on_server.data_models.has(context):
        existing = Existing(context=context, iri=_iris(on_server).name(context))
        return _existing_step(existing, item=context, needs=data_model)
    vocabulary = on_server.vocabularies.get(definition.controlled_vocabulary or "")

    def create(known_values: KnownValues) -> _Outcome:
        version = known_values.get(data_model, DataModelVersion)
        result = property_primitives.create_property(
            session, project.shortcode, definition, version=version, project=project, vocabulary=vocabulary
        )
        return _keep_version(known_values, data_model, result)

    return Step(context=context, item=context, run=create, needs=(data_model, *definition.references))


def _cardinality_steps(session: Session, on_server: ProjectOnServer, cls: ResourceClass) -> Iterator[_Step]:
    """
    The display order is the order of the input, and the properties of `part_of` come last.
    If the class exists, its missing properties come after the ones that it has.
    """
    positions = count(on_server.data_models.next_position(cls.name))
    for cardinality in (*cls.cardinalities, *part_of_cardinalities(cls)):
        definition = CardinalityDefinition.from_cardinality(cardinality, class_name=cls.name)
        if on_server.data_models.has(definition.as_context()):
            yield _existing_step(Existing(context=definition.as_context()), item=cls.name, needs=cls.name)
        else:
            yield _cardinality_step(session, on_server, definition, next(positions))


def _cardinality_step(
    session: Session, on_server: ProjectOnServer, definition: CardinalityDefinition, position: int
) -> _Step:
    project = on_server.data_models.project
    data_model = DataModelContext(data_model=definition.data_model)

    def add(known_values: KnownValues) -> _Outcome:
        version = known_values.get(data_model, DataModelVersion)
        result = cardinality_primitives.add_cardinality(
            session, project.shortcode, definition, position=position, version=version, project=project
        )
        return _keep_version(known_values, data_model, result)

    return Step(
        context=definition.as_context(),
        item=definition.class_name,
        run=add,
        needs=(data_model, *definition.references),
    )


def _visibility_steps(
    session: Session, on_server: ProjectOnServer, definition: VisibilityDefinition
) -> Iterator[_Step]:
    """No step for a public item, except if the server has another visibility for the item."""
    grants = on_server.visibilities.get(definition.target)
    is_same = grants is not None and definition.has_grants(grants)
    if definition.is_public and (grants is None or is_same):
        return
    context, project = definition.as_context(), on_server.data_models.project

    def add(_: KnownValues) -> _Outcome:
        if is_same:
            return Success(Existing(context=context))
        if grants is not None:
            return Failure(VisibilityMismatch(context=context))
        return skip_existing(
            visibility_primitives.add_visibility(session, project.shortcode, definition, project=project)
        )

    yield Step(context=context, item=definition.item, run=add, needs=(definition.item,))


def _existing_step(existing: Existing, *, item: Context, needs: Context) -> _Step:
    """The read before the plan found the item, thus the step sends no request."""
    return Step(context=existing.context, item=item, run=lambda _: Success(existing), needs=(needs,))


def _keep_version[A: Created | Written](
    known_values: KnownValues,
    data_model: DataModelContext,
    result: Result[InDataModel[A], AlreadyExists | DataModelProblem],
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
