"""The writes of a run, one function for each step, in the order of `ProgressStep`."""

from __future__ import annotations

from collections.abc import Callable
from collections.abc import Sequence
from dataclasses import dataclass

from dsp_vre._create import to_parsed
from dsp_vre._create.exceptions import UnableToCreateProjectError
from dsp_vre._create.models.create_problems import UploadProblemType
from dsp_vre._create.models.parsed_ontology import ParsedProperty
from dsp_vre._create.models.parsed_project import GlobalLimitedViewPermission
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre._create.models.server_project_info import GroupNameToIriLookup
from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre._create.models.server_project_info import ProjectExists
from dsp_vre._create.models.server_project_info import ProjectIriLookup
from dsp_vre._create.progress import StepTracker
from dsp_vre._create.server.cardinalities import add_all_cardinalities
from dsp_vre._create.server.classes import create_all_classes
from dsp_vre._create.server.default_permissions import create_default_permissions
from dsp_vre._create.server.default_permissions import create_overrules
from dsp_vre._create.server.group_users import create_groups
from dsp_vre._create.server.group_users import create_users
from dsp_vre._create.server.group_users import get_existing_group_to_iri_lookup
from dsp_vre._create.server.lists import create_lists
from dsp_vre._create.server.ontology import create_new_ontologies
from dsp_vre._create.server.project import create_project
from dsp_vre._create.server.properties import create_all_properties
from dsp_vre._create.to_parsed import ProjectIris
from dsp_vre._create.to_result import StepResult
from dsp_vre._create.to_result import created_items
from dsp_vre._create.to_result import listed
from dsp_vre._create.to_result import rejection
from dsp_vre._create.to_result import rejections
from dsp_vre._part_of import custom_properties
from dsp_vre.clients.group_user_clients_live import GroupClientLive
from dsp_vre.clients.ontology_create_client_live import OntologyCreateClientLive
from dsp_vre.clients.permissions_client_live import PermissionsClientLive
from dsp_vre.data_model.models.classes import ResourceClass
from dsp_vre.data_model.models.properties import IsPartOfProperty
from dsp_vre.data_model.models.properties import Property
from dsp_vre.data_model.models.properties import SeqnumProperty
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.complete_input import ProjectInput
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import NodeContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.problem_types import AlreadyExists
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.session import Session
from dsp_vre.project.models.legal_settings import ProjectLegalSettings
from dsp_vre.project.models.project import Project

_USER_PROBLEMS = {UploadProblemType.USER_COULD_NOT_BE_CREATED, UploadProblemType.USER_EXISTS_WITH_DIFFERENT_CREDENTIALS}


# the properties of the input and the custom properties of `part_of`
type WrittenProperty = Property | IsPartOfProperty | SeqnumProperty


@dataclass(frozen=True, kw_only=True)
class WriteContext:
    """What each step of one run needs."""

    session: Session
    project_iri: str
    project_input: ProjectInput
    existing: ExistingItems
    member_usernames: frozenset[str]
    iris: ProjectIris
    send: Callable[[ProgressEvent], None]

    def exists(self, item: ResourceClass | WrittenProperty) -> bool:
        existing = self.existing
        return item.name in existing.plain_classes | existing.classes_with_file | existing.properties

    def tracker(self, step: ProgressStep, total: int) -> StepTracker:
        tracker = StepTracker(send=self.send, step=step, total=total)
        tracker.start()
        return tracker


@dataclass(frozen=True, kw_only=True)
class DataModelOutcome:
    """
    The data models after their step. `writable` are the data models that exist on the server now:
    the ones that existed and the ones that the run created. The items of a rejected data model are not written.
    """

    result: StepResult
    onto_lookup: ProjectIriLookup
    writable: frozenset[str]

    def accepts(self, item: ResourceClass | WrittenProperty) -> bool:
        return item.name.data_model in self.writable


def new_project(
    project: Project,
    legal_settings: ProjectLegalSettings | None,
    session: Session,
    send: Callable[[ProgressEvent], None],
) -> tuple[str, StepResult] | Failure:
    """The project and its legal settings. A rejection is a `Failure`, because nothing is written."""
    tracker = StepTracker(send=send, step=ProgressStep.PROJECT, total=1)
    tracker.start()
    context = ProjectContext(shortcode=project.shortcode)
    try:
        outcome = create_project(to_parsed.project_metadata(project, legal_settings), session.authentication)
    except UnableToCreateProjectError as error:
        return Failure(problems=(rejection(str(error), context),))
    if isinstance(outcome, ProjectExists):
        return Failure(problems=(ProblemDetails(detail=AlreadyExists(), context=context),))
    tracker.item_done()
    created = [CreatedItem(context=context, iri=outcome.iri)]
    if legal_settings is not None:
        created.append(CreatedItem(context=LegalSettingsContext(shortcode=project.shortcode), iri=outcome.iri))
    return outcome.iri, StepResult(created=tuple(created))


def skipped_legal_settings(
    legal_settings: ProjectLegalSettings | None, shortcode: str, send: Callable[[ProgressEvent], None]
) -> StepResult:
    """`add_to_project()` does not change the legal settings of a project that exists."""
    if legal_settings is None:
        return StepResult()
    tracker = StepTracker(send=send, step=ProgressStep.PROJECT, total=1)
    tracker.start()
    tracker.item_done()
    return StepResult(skipped=(SkippedItem(context=LegalSettingsContext(shortcode=shortcode)),))


def controlled_vocabularies(ctx: WriteContext) -> tuple[StepResult, ListNameToIriLookup]:
    vocabularies = ctx.project_input.controlled_vocabularies
    tracker = ctx.tracker(ProgressStep.CONTROLLED_VOCABULARIES, len(vocabularies))
    lookup, problems = create_lists(
        to_parsed.lists(vocabularies),
        ctx.project_input.shortcode,
        ctx.session.authentication,
        ctx.project_iri,
        tracker.item_done,
    )
    new = [x for x in vocabularies if x.name not in ctx.existing.controlled_vocabularies]
    nodes = {name: NodeContext(node=name) for x in new for name in x.node_names()}
    result = StepResult(
        created=created_items((x.as_context(), lookup.get_iri(x.name)) for x in new),
        skipped=tuple(SkippedItem(context=x.as_context()) for x in vocabularies if x not in new),
        failed=rejections(listed(problems), nodes | {x.name: x.as_context() for x in new}),
    )
    return result, lookup


def groups(ctx: WriteContext) -> tuple[StepResult, GroupNameToIriLookup]:
    items = ctx.project_input.groups
    tracker = ctx.tracker(ProgressStep.GROUPS, len(items))
    client = GroupClientLive(ctx.session.server, ctx.session.authentication)
    # dsp-vre names a group by its name only, thus the lookup needs no shortname
    lookup = get_existing_group_to_iri_lookup(client, ctx.project_iri, shortname="")
    lookup, problems = create_groups(to_parsed.groups(items), client, ctx.project_iri, lookup, tracker.item_done)
    new = [x for x in items if x.name not in ctx.existing.groups]
    result = StepResult(
        created=created_items((x.as_context(), lookup.get_iri(x.name)) for x in new),
        skipped=tuple(SkippedItem(context=x.as_context()) for x in items if x not in new),
        failed=rejections(listed(problems), {x.name: x.as_context() for x in new}),
    )
    return result, lookup


def users_and_memberships(ctx: WriteContext, group_lookup: GroupNameToIriLookup) -> StepResult:
    """A membership of a user that is a member of the project is skipped."""
    users = ctx.project_input.users
    memberships = ctx.project_input.memberships
    to_write = [x for x in memberships if x.username not in ctx.member_usernames]
    membership_tracker = StepTracker(send=ctx.send, step=ProgressStep.MEMBERSHIPS, total=len(memberships))
    user_tracker = StepTracker(send=ctx.send, step=ProgressStep.USERS, total=len(users), then=membership_tracker)
    user_tracker.start()
    lookup, collected = create_users(
        to_parsed.users(users),
        to_parsed.memberships(to_write),
        group_lookup,
        ctx.session.authentication,
        ctx.project_iri,
        user_tracker.item_done,
        membership_tracker.item_done,
    )
    for _ in range(len(memberships) - len(to_write)):
        membership_tracker.item_done()
    problems = listed(collected)
    new = [x for x in users if x.username not in ctx.existing.usernames]
    user_problems = [x for x in problems if x.problem in _USER_PROBLEMS]
    membership_problems = [x for x in problems if x.problem not in _USER_PROBLEMS]
    failed_memberships = {x.problematic_object for x in membership_problems}
    contexts = {x.username: _membership_context(ctx, x.username) for x in memberships}
    return StepResult(
        created=created_items((x.as_context(), lookup.get_iri(x.username)) for x in new)
        + created_items(
            (contexts[x.username], lookup.get_iri(x.username)) for x in to_write if x.username not in failed_memberships
        ),
        skipped=tuple(SkippedItem(context=x.as_context()) for x in users if x not in new and lookup.get_iri(x.username))
        + tuple(SkippedItem(context=contexts[x.username]) for x in memberships if x not in to_write),
        failed=rejections(user_problems, {x.username: x.as_context() for x in users})
        + rejections(membership_problems, contexts),
    )


def _membership_context(ctx: WriteContext, username: str) -> MembershipContext:
    return MembershipContext(shortcode=ctx.project_input.shortcode, username=username)


def data_models(ctx: WriteContext) -> DataModelOutcome:
    models = ctx.project_input.data_models
    tracker = ctx.tracker(ProgressStep.DATA_MODELS, len(models))
    client = OntologyCreateClientLive(ctx.session.server, ctx.session.authentication)
    onto_lookup, problems = create_new_ontologies(
        to_parsed.ontologies(data_models=models, classes=(), properties=(), iris=ctx.iris),
        ctx.project_iri,
        ctx.project_input.shortcode,
        client,
        tracker.item_done,
    )
    new = [x for x in models if x.name not in ctx.existing.data_models]
    written = tuple(x for x in new if onto_lookup.does_onto_exist(x.name))
    rejected = [x for x in new if x not in written]
    result = StepResult(
        created=created_items((x.as_context(), onto_lookup.onto_iris.get(x.name)) for x in written),
        skipped=tuple(SkippedItem(context=x.as_context()) for x in models if x not in new),
        failed=tuple(
            rejection(f"{problem.problem} {problem.problematic_object}", DataModelContext(data_model=model.name))
            for model, problem in zip(rejected, listed(problems), strict=False)
        ),
    )
    writable = frozenset(ctx.existing.data_models | {x.name for x in written})
    return DataModelOutcome(result=result, onto_lookup=onto_lookup, writable=writable)


def classes(ctx: WriteContext, models: DataModelOutcome) -> tuple[StepResult, CreatedIriCollection]:
    """The properties of the server count as created, because the cardinalities of new classes can use them."""
    items = ctx.project_input.classes
    tracker = ctx.tracker(ProgressStep.CLASSES, len(items))
    created_iris = CreatedIriCollection(created_properties={ctx.iris.name(x) for x in ctx.existing.properties})
    to_write = _new_items(items, ctx, models, tracker)
    problems = None
    if to_write:
        created_iris, problems = create_all_classes(
            [to_parsed.parsed_class(x, ctx.iris) for x in to_write],
            models.onto_lookup,
            created_iris,
            _ontology_client(ctx),
            tracker.item_done,
        )
    result = StepResult(
        created=created_items(
            (x.name, ctx.iris.name(x.name)) for x in to_write if ctx.iris.name(x.name) in created_iris.created_classes
        ),
        skipped=_skipped(items, ctx),
        failed=rejections(listed(problems), {ctx.iris.name(x.name): x.name for x in to_write}),
    )
    return result, created_iris


def properties(
    ctx: WriteContext, models: DataModelOutcome, created_iris: CreatedIriCollection, list_lookup: ListNameToIriLookup
) -> StepResult:
    items = _properties_of_the_run(ctx)
    tracker = ctx.tracker(ProgressStep.PROPERTIES, len(items))
    to_write = _new_items(items, ctx, models, tracker)
    problems = None
    if to_write:
        _, problems = create_all_properties(
            _parsed_properties(ctx, to_write),
            models.onto_lookup,
            created_iris,
            list_lookup,
            _ontology_client(ctx),
            tracker.item_done,
        )
    return StepResult(
        created=created_items(
            (x.name, ctx.iris.name(x.name))
            for x in to_write
            if ctx.iris.name(x.name) in created_iris.created_properties
        ),
        skipped=_skipped(items, ctx),
        failed=rejections(listed(problems), {ctx.iris.name(x.name): x.name for x in to_write}),
    )


def _properties_of_the_run(ctx: WriteContext) -> list[WrittenProperty]:
    """The properties of the input, then the custom properties of `part_of`."""
    return [*ctx.project_input.properties, *custom_properties(ctx.project_input.classes)]


def _parsed_properties(ctx: WriteContext, to_write: Sequence[WrittenProperty]) -> list[ParsedProperty]:
    names = {ctx.iris.name(x.name) for x in to_write}
    own = [
        to_parsed.parsed_property(x, ctx.iris) for x in to_write if not isinstance(x, IsPartOfProperty | SeqnumProperty)
    ]
    parts = [x for x in to_parsed.part_of_properties(ctx.project_input.classes, ctx.iris) if x.name in names]
    return own + parts


def cardinalities(ctx: WriteContext, models: DataModelOutcome, created_iris: CreatedIriCollection) -> StepResult:
    """One item for each class with cardinalities. A created class is the created item of its cardinalities."""
    items = [x for x in ctx.project_input.classes if to_parsed.has_cardinalities(x)]
    tracker = ctx.tracker(ProgressStep.CARDINALITIES, len(items))
    to_write = _new_items(items, ctx, models, tracker)
    if not to_write:
        return StepResult()
    ontologies = to_parsed.cardinalities_by_data_model(to_write, ctx.iris)
    problems = add_all_cardinalities(
        ontologies, models.onto_lookup, created_iris, _ontology_client(ctx), tracker.item_done
    )
    contexts = {
        f"{x.name.to_string()} / {c.property_name.to_string()}": x.name for x in to_write for c in x.cardinalities
    }
    return StepResult(failed=rejections(listed(problems), contexts))


def default_permissions(ctx: WriteContext, models: DataModelOutcome, created_iris: CreatedIriCollection) -> StepResult:
    """The default permissions of a new project, and the overrules of its private items and files."""
    tracker = ctx.tracker(ProgressStep.PERMISSIONS, 1)
    permissions = to_parsed.permissions(
        ctx.project_input.permission_settings, *_written_items(ctx, models), iris=ctx.iris
    )
    is_written = create_default_permissions(_permissions_client(ctx), permissions, created_iris)
    tracker.item_done()
    context = PermissionSettingsContext(shortcode=ctx.project_input.shortcode)
    if is_written:
        return StepResult(created=(CreatedItem(context=context, iri=ctx.project_iri),))
    return StepResult(failed=(rejection("The default permissions could not be created.", context),))


def overrules(ctx: WriteContext, models: DataModelOutcome, created_iris: CreatedIriCollection) -> StepResult:
    """
    `add_to_project()` does not change the permission settings of a project that exists.
    It adds the overrules of the new private items and files.
    """
    permissions = to_parsed.permissions(None, *_written_items(ctx, models), iris=ctx.iris)
    has_overrules = (
        permissions.overrule_private is not None
        or permissions.overrule_limited_view != GlobalLimitedViewPermission.NONE
    )
    settings = ctx.project_input.permission_settings
    tracker = ctx.tracker(ProgressStep.PERMISSIONS, 1 if settings or has_overrules else 0)
    context = PermissionSettingsContext(shortcode=ctx.project_input.shortcode)
    skipped = () if settings is None else (SkippedItem(context=context),)
    is_written = not has_overrules or create_overrules(_permissions_client(ctx), permissions, created_iris)
    if tracker.total:
        tracker.item_done()
    failed = (
        () if is_written else (rejection("The default permissions of the new items could not be created.", context),)
    )
    return StepResult(skipped=skipped, failed=failed)


def _new_items[T: ResourceClass | WrittenProperty](
    items: Sequence[T], ctx: WriteContext, models: DataModelOutcome, tracker: StepTracker
) -> list[T]:
    """
    The items to write: the new items of the data models on the server.
    Each other item is done at once: it exists, or the server rejected its data model.
    """
    to_write = [x for x in items if models.accepts(x) and not ctx.exists(x)]
    for _ in range(len(items) - len(to_write)):
        tracker.item_done()
    return to_write


def _skipped(items: Sequence[ResourceClass | WrittenProperty], ctx: WriteContext) -> tuple[SkippedItem, ...]:
    return tuple(SkippedItem(context=x.name) for x in items if ctx.exists(x))


def _written_items(ctx: WriteContext, models: DataModelOutcome) -> tuple[list[ResourceClass], list[WrittenProperty]]:
    """The new items of the run, for their default permissions."""
    return (
        [x for x in ctx.project_input.classes if models.accepts(x) and not ctx.exists(x)],
        [x for x in _properties_of_the_run(ctx) if models.accepts(x) and not ctx.exists(x)],
    )


def _ontology_client(ctx: WriteContext) -> OntologyCreateClientLive:
    return OntologyCreateClientLive(ctx.session.server, ctx.session.authentication)


def _permissions_client(ctx: WriteContext) -> PermissionsClientLive:
    return PermissionsClientLive(
        server=ctx.session.server, auth=ctx.session.authentication, project_iri=ctx.project_iri
    )
