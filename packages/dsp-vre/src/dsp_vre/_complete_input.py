"""
The checks of the complete input: the rules across items.
Each operation runs the checks of the kinds of items that it writes. `check_complete_input` runs all.

A reference resolves to an item of the input or to an item on the server.
`validate()` of each item checks the rules of the item itself.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from typing import TYPE_CHECKING

from dsp_vre._data_model.models.classes import ImageClass
from dsp_vre._data_model.models.classes import PlainClass
from dsp_vre._data_model.models.properties import ControlledVocabularyProperty
from dsp_vre._data_model.models.properties import LinkProperty
from dsp_vre._data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre._models.contexts import MembershipContext
from dsp_vre._models.contexts import NodeContext
from dsp_vre._models.problem_types import CircularInheritance
from dsp_vre._models.problem_types import CompleteInputProblem
from dsp_vre._models.problem_types import DataModelCompleteProblem
from dsp_vre._models.problem_types import DuplicateName
from dsp_vre._models.problem_types import FileVisibilityInPrivateProject
from dsp_vre._models.problem_types import IsPartOfWithSeveralTargets
from dsp_vre._models.problem_types import LinkTargetWithoutFile
from dsp_vre._models.problem_types import PartOfPropertyInCardinalities
from dsp_vre._models.problem_types import PartOfTargetNotPlain
from dsp_vre._models.problem_types import UnresolvedReference
from dsp_vre._models.problem_types import UserMismatch
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._part_of import custom_properties
from dsp_vre._part_of import is_part_of_targets
from dsp_vre._permissions.models.users import UserAccount
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility
from dsp_vre._user_match import is_user_mismatch

if TYPE_CHECKING:
    from collections.abc import Container
    from collections.abc import Iterable
    from collections.abc import Mapping
    from collections.abc import Sequence

    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._models.complete_input import ExistingItems
    from dsp_vre._models.complete_input import ProjectInput
    from dsp_vre._models.contexts import Context
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._permissions.models.users import ProjectMembership

_OPEN_FILE_VISIBILITIES = frozenset({FileVisibility.PUBLIC, FileVisibility.LIMITED_VIEW})


def check_complete_input(
    project_input: ProjectInput, *, existing: ExistingItems
) -> tuple[ProblemDetails[CompleteInputProblem], ...]:
    """All problems across the items of the input. `existing` holds the items of the project on the server."""
    known = _known_items(project_input, existing)
    return (
        *data_model_problems(project_input, existing=existing),
        *_private_project_problems(project_input),
        *(
            p
            for m in project_input.memberships
            for p in _membership_reference_problems(m, project_input.shortcode, known)
        ),
        *controlled_vocabulary_problems(project_input, existing=existing),
        *group_problems(project_input),
        *_duplicate_names([(user.username, user.as_context()) for user in project_input.users]),
    )


def data_model_problems(
    project_input: ProjectInput, *, existing: ExistingItems
) -> tuple[ProblemDetails[DataModelCompleteProblem], ...]:
    """The problems across the data models, classes and properties of the input, and with the items on the server."""
    known = _known_items(project_input, existing)
    part_properties = custom_properties(project_input.classes)
    part_names = frozenset(prop.name for prop in part_properties)
    return (
        *(p for cls in project_input.classes for p in _class_reference_problems(cls, known)),
        *(p for cls in project_input.classes for p in _part_of_problems(cls, known)),
        *(
            p
            for prop in part_properties
            for p in _unresolved_strings([prop.name.data_model], known.data_models, prop.name)
        ),
        *(p for cls in project_input.classes for p in _part_of_cardinality_problems(cls, part_names)),
        *_several_targets_problems(project_input.classes),
        *(p for prop in project_input.properties for p in _property_reference_problems(prop, known)),
        *(p for prop in project_input.properties for p in _link_target_problems(prop, known)),
        *_duplicate_data_model_items(project_input),
        *_circular_inheritance_problems({c.name: c.project_super_classes for c in project_input.classes}),
        *_circular_inheritance_problems({p.name: p.project_super_properties for p in project_input.properties}),
    )


def controlled_vocabulary_problems(
    project_input: ProjectInput, *, existing: ExistingItems
) -> tuple[ProblemDetails[DuplicateName], ...]:
    """The vocabularies of the input that share a name, and the node names that occur more than once."""
    named = [(vocabulary.name, vocabulary.as_context()) for vocabulary in project_input.controlled_vocabularies]
    return _duplicate_names(named) + _duplicate_node_problems(project_input, existing)


def group_problems(project_input: ProjectInput) -> tuple[ProblemDetails[DuplicateName], ...]:
    """The groups of the input that share a name."""
    return _duplicate_names([(group.name, group.as_context()) for group in project_input.groups])


def _known_items(project_input: ProjectInput, existing: ExistingItems) -> ExistingItems:
    """The items of the input and the items on the server together."""
    input_classes = project_input.classes
    return replace(
        existing,
        data_models=existing.data_models | {dm.name for dm in project_input.data_models},
        plain_classes=existing.plain_classes | {c.name for c in input_classes if isinstance(c, PlainClass)},
        classes_with_file=existing.classes_with_file | {c.name for c in input_classes if not isinstance(c, PlainClass)},
        properties=existing.properties
        | {p.name for p in project_input.properties}
        | {p.name for p in custom_properties(input_classes)},
        groups=existing.groups | {group.name for group in project_input.groups},
        users=existing.users | _created_accounts(project_input, existing),
        controlled_vocabularies=existing.controlled_vocabularies
        | {v.name for v in project_input.controlled_vocabularies},
    )


def _created_accounts(project_input: ProjectInput, existing: ExistingItems) -> set[UserAccount]:
    """The users of the input that are created: a user whose username or email is on the server is skipped."""
    usernames = {x.username for x in existing.users}
    emails = {x.email for x in existing.users}
    return {
        UserAccount(username=user.username, email=user.email)
        for user in project_input.users
        if user.username not in usernames and user.email not in emails
    }


def _class_reference_problems(
    cls: ResourceClass, known: ExistingItems
) -> tuple[ProblemDetails[UnresolvedReference], ...]:
    """The references of a class that do not resolve: data model, super classes, `part_of`, cardinalities."""
    context = cls.name
    known_classes = known.plain_classes | known.classes_with_file
    part_of = cls.part_of.target if isinstance(cls, ImageClass) and cls.part_of is not None else None
    class_refs = [ref for ref in (*cls.project_super_classes, part_of) if ref is not None]
    return (
        _unresolved_strings([context.data_model], known.data_models, context)
        + _unresolved_names(class_refs, known_classes, context)
        + _unresolved_names([c.property_name for c in cls.cardinalities], known.properties, context)
    )


def _private_project_problems(
    project_input: ProjectInput,
) -> tuple[ProblemDetails[FileVisibilityInPrivateProject], ...]:
    """In a private project, no class has the file visibility `PUBLIC` or `LIMITED_VIEW`."""
    settings = project_input.permission_settings
    if settings is None or settings.visibility != Visibility.PRIVATE:
        return ()
    return tuple(
        ProblemDetails(detail=FileVisibilityInPrivateProject(file_visibility=cls.file_visibility), context=cls.name)
        for cls in project_input.classes
        if not isinstance(cls, PlainClass) and cls.file_visibility in _OPEN_FILE_VISIBILITIES
    )


def _property_reference_problems(
    prop: Property, known: ExistingItems
) -> tuple[ProblemDetails[UnresolvedReference], ...]:
    """
    The references of a property that do not resolve:
    data model, subject class, super properties, target restriction, controlled vocabulary.
    """
    context = prop.name
    known_classes = known.plain_classes | known.classes_with_file
    target = prop.target_restriction if isinstance(prop, LinkProperty | LinkToClassWithFileProperty) else None
    class_refs = [ref for ref in (prop.subject_class, target) if ref is not None]
    return (
        _unresolved_strings([context.data_model], known.data_models, context)
        + _unresolved_names(class_refs, known_classes, context)
        + _unresolved_names(prop.project_super_properties, known.properties, context)
        + _unresolved_strings(_vocabulary_refs(prop), known.controlled_vocabularies, context)
    )


def _part_of_problems(cls: ResourceClass, known: ExistingItems) -> tuple[ProblemDetails[PartOfTargetNotPlain], ...]:
    """The target of `part_of` is a known class with a file. A target that does not resolve is not a problem here."""
    if not isinstance(cls, ImageClass) or cls.part_of is None or cls.part_of.target not in known.classes_with_file:
        return ()
    return (ProblemDetails(detail=PartOfTargetNotPlain(target=cls.part_of.target.to_string()), context=cls.name),)


def _several_targets_problems(
    classes: Iterable[ResourceClass],
) -> tuple[ProblemDetails[IsPartOfWithSeveralTargets], ...]:
    """A custom `is_part_of` property has one target, because its object on the server is one class."""
    return tuple(
        ProblemDetails(
            detail=IsPartOfWithSeveralTargets(
                property=prop.name.to_string(), targets=", ".join(t.to_string() for t in targets)
            ),
            context=prop.name,
        )
        for prop, targets in is_part_of_targets(classes).items()
        if len(targets) > 1
    )


def _part_of_cardinality_problems(
    cls: ResourceClass, part_names: frozenset[PropertyName]
) -> tuple[ProblemDetails[PartOfPropertyInCardinalities], ...]:
    """`part_of` adds the cardinality of its properties, always `ONE`. No class names them in its cardinalities."""
    return tuple(
        ProblemDetails(detail=PartOfPropertyInCardinalities(property=c.property_name.to_string()), context=cls.name)
        for c in cls.cardinalities
        if c.property_name in part_names
    )


def _link_target_problems(prop: Property, known: ExistingItems) -> tuple[ProblemDetails[LinkTargetWithoutFile], ...]:
    """The target is a known class without a file. A target that does not resolve is not a problem here."""
    if not isinstance(prop, LinkToClassWithFileProperty) or prop.target_restriction not in known.plain_classes:
        return ()
    return (
        ProblemDetails(detail=LinkTargetWithoutFile(target=prop.target_restriction.to_string()), context=prop.name),
    )


def _membership_reference_problems(
    membership: ProjectMembership, shortcode: str, known: ExistingItems
) -> tuple[ProblemDetails[UserMismatch | UnresolvedReference], ...]:
    """A user with only the username or only the email of the membership, and the references that do not resolve."""
    context = MembershipContext(shortcode=shortcode, username=membership.user.username)
    return _user_problems(membership, known.users, context) + _unresolved_strings(
        membership.groups, known.groups, context
    )


def _user_problems(
    membership: ProjectMembership, accounts: frozenset[UserAccount], context: MembershipContext
) -> tuple[ProblemDetails[UserMismatch | UnresolvedReference], ...]:
    if is_user_mismatch(membership, accounts):
        mismatch = UserMismatch(username=membership.user.username, email=membership.user.email)
        return (ProblemDetails(detail=mismatch, context=context),)
    return _unresolved_strings([membership.user.username], {x.username for x in accounts}, context)


def _duplicate_data_model_items(project_input: ProjectInput) -> tuple[ProblemDetails[DuplicateName], ...]:
    """One problem for each name that two data models, two classes or two properties share."""
    named_groups: tuple[list[tuple[str, Context]], ...] = (
        [(data_model.name, data_model.as_context()) for data_model in project_input.data_models],
        [(cls.name.to_string(), cls.as_context()) for cls in project_input.classes],
        [
            (prop.name.to_string(), prop.as_context())
            for prop in (*project_input.properties, *custom_properties(project_input.classes))
        ],
    )
    return tuple(problem for named_items in named_groups for problem in _duplicate_names(named_items))


def _duplicate_names(named_items: Sequence[tuple[str, Context]]) -> tuple[ProblemDetails[DuplicateName], ...]:
    """One problem for each pair of name and context that occurs more than once."""
    counts = Counter(named_items)
    return tuple(
        ProblemDetails(detail=DuplicateName(name=name), context=context)
        for (name, context), count in counts.items()
        if count > 1
    )


def _duplicate_node_problems(
    project_input: ProjectInput, existing: ExistingItems
) -> tuple[ProblemDetails[DuplicateName], ...]:
    """
    A node name is unique in the project.
    A vocabulary of the input that is on the server is skipped, thus its nodes are only in `existing`.
    """
    new_vocabularies = [
        v for v in project_input.controlled_vocabularies if v.name not in existing.controlled_vocabularies
    ]
    name_sources = [*(v.node_names() for v in new_vocabularies), existing.node_names]
    counts = Counter(name for names in name_sources for name in names)
    return tuple(
        ProblemDetails(detail=DuplicateName(name=name), context=NodeContext(node=name))
        for name, count in counts.items()
        if count > 1
    )


def _vocabulary_refs(prop: Property) -> tuple[str, ...]:
    return (prop.controlled_vocabulary.name,) if isinstance(prop, ControlledVocabularyProperty) else ()


def _unresolved_strings(
    refs: Iterable[str], known: Container[str], context: Context
) -> tuple[ProblemDetails[UnresolvedReference], ...]:
    """One problem for each name of a data model, vocabulary, user or group that is not known."""
    return tuple(
        ProblemDetails(detail=UnresolvedReference(target=ref), context=context) for ref in refs if ref not in known
    )


def _unresolved_names(
    refs: Iterable[ClassName | PropertyName], known: Container[ClassName | PropertyName], context: Context
) -> tuple[ProblemDetails[UnresolvedReference], ...]:
    """One problem for each class or property name that is not known."""
    return tuple(
        ProblemDetails(detail=UnresolvedReference(target=ref.to_string()), context=context)
        for ref in refs
        if ref not in known
    )


def _circular_inheritance_problems[N: (ClassName, PropertyName)](
    supers: Mapping[N, tuple[N, ...]],
) -> tuple[ProblemDetails[CircularInheritance], ...]:
    """One problem for each inheritance of the input that is part of a cycle. Items on the server have no cycle."""
    return tuple(
        ProblemDetails(detail=CircularInheritance(super_name=super_name), context=item)
        for item, item_supers in supers.items()
        for super_name in item_supers
        if item in _ancestors(super_name, supers)
    )


def _ancestors[N: (ClassName, PropertyName)](start: N, supers: Mapping[N, tuple[N, ...]]) -> set[N]:
    """`start` and all items that it inherits from in the input, directly or not."""
    found: set[N] = set()
    to_visit = [start]
    while to_visit:
        current = to_visit.pop()
        if current not in found:
            found.add(current)
            to_visit.extend(supers.get(current, ()))
    return found
