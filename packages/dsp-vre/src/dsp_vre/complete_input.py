"""
The check of the complete input: the rules across items.

A reference resolves to an item of the input or to an item on the server.
`validate()` of each item checks the rules of the item itself.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from dsp_vre.data_model.models.classes import ImageClass
from dsp_vre.data_model.models.classes import PlainClass
from dsp_vre.data_model.models.properties import ControlledVocabularyProperty
from dsp_vre.data_model.models.properties import LinkProperty
from dsp_vre.data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre.models.problem_types import FileVisibilityInPrivateProject
from dsp_vre.models.problem_types import LinkTargetWithoutFile
from dsp_vre.models.problem_types import PartOfTargetNotPlain
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

if TYPE_CHECKING:
    from collections.abc import Container
    from collections.abc import Iterable

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.complete_input import ExistingItems
    from dsp_vre.models.complete_input import ProjectInput
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import PropertyName

_OPEN_FILE_VISIBILITIES = frozenset({FileVisibility.PUBLIC, FileVisibility.LIMITED_VIEW})


def check_complete_input(project_input: ProjectInput, *, existing: ExistingItems) -> tuple[ProblemDetails, ...]:
    """All problems across the items of the input. `existing` holds the items of the project on the server."""
    known = _known_items(project_input, existing)
    checks = (
        *(_class_reference_problems(cls, known) for cls in project_input.classes),
        *(_part_of_problems(cls, known) for cls in project_input.classes),
        _private_project_problems(project_input),
        *(_property_reference_problems(prop, known) for prop in project_input.properties),
        *(_link_target_problems(prop, known) for prop in project_input.properties),
    )
    return tuple(problem for problems in checks for problem in problems)


def _known_items(project_input: ProjectInput, existing: ExistingItems) -> ExistingItems:
    """The items of the input and the items on the server together."""
    input_classes = project_input.classes
    return replace(
        existing,
        data_models=existing.data_models | {dm.name for dm in project_input.data_models},
        plain_classes=existing.plain_classes | {c.name for c in input_classes if isinstance(c, PlainClass)},
        classes_with_file=existing.classes_with_file | {c.name for c in input_classes if not isinstance(c, PlainClass)},
        properties=existing.properties | {p.name for p in project_input.properties},
        controlled_vocabularies=existing.controlled_vocabularies
        | {v.name for v in project_input.controlled_vocabularies},
    )


def _class_reference_problems(cls: ResourceClass, known: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The references of a class that do not resolve: data model, super classes, `part_of`, cardinalities."""
    context = cls.name
    known_classes = known.plain_classes | known.classes_with_file
    part_of = cls.part_of if isinstance(cls, ImageClass) else None
    class_refs = [ref for ref in (*cls.project_super_classes, part_of) if ref is not None]
    return (
        _unresolved_strings([context.data_model], known.data_models, context)
        + _unresolved_names(class_refs, known_classes, context)
        + _unresolved_names([c.property_name for c in cls.cardinalities], known.properties, context)
    )


def _private_project_problems(project_input: ProjectInput) -> tuple[ProblemDetails, ...]:
    """In a private project, no class has the file visibility `PUBLIC` or `LIMITED_VIEW`."""
    settings = project_input.permission_settings
    if settings is None or settings.visibility != Visibility.PRIVATE:
        return ()
    return tuple(
        ProblemDetails(detail=FileVisibilityInPrivateProject(file_visibility=cls.file_visibility), context=cls.name)
        for cls in project_input.classes
        if not isinstance(cls, PlainClass) and cls.file_visibility in _OPEN_FILE_VISIBILITIES
    )


def _property_reference_problems(prop: Property, known: ExistingItems) -> tuple[ProblemDetails, ...]:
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


def _part_of_problems(cls: ResourceClass, known: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The target of `part_of` is a known class with a file. A target that does not resolve is not a problem here."""
    if not isinstance(cls, ImageClass) or cls.part_of not in known.classes_with_file:
        return ()
    return (ProblemDetails(detail=PartOfTargetNotPlain(target=cls.part_of.to_string()), context=cls.name),)


def _link_target_problems(prop: Property, known: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The target is a known class without a file. A target that does not resolve is not a problem here."""
    if not isinstance(prop, LinkToClassWithFileProperty) or prop.target_restriction not in known.plain_classes:
        return ()
    return (
        ProblemDetails(detail=LinkTargetWithoutFile(target=prop.target_restriction.to_string()), context=prop.name),
    )


def _vocabulary_refs(prop: Property) -> tuple[str, ...]:
    return (prop.controlled_vocabulary.name,) if isinstance(prop, ControlledVocabularyProperty) else ()


def _unresolved_strings(refs: Iterable[str], known: Container[str], context: Context) -> tuple[ProblemDetails, ...]:
    """One problem for each name of a data model, vocabulary, user or group that is not known."""
    return tuple(
        ProblemDetails(detail=UnresolvedReference(target=ref), context=context) for ref in refs if ref not in known
    )


def _unresolved_names(
    refs: Iterable[ClassName | PropertyName], known: Container[ClassName | PropertyName], context: Context
) -> tuple[ProblemDetails, ...]:
    """One problem for each class or property name that is not known."""
    return tuple(
        ProblemDetails(detail=UnresolvedReference(target=ref.to_string()), context=context)
        for ref in refs
        if ref not in known
    )
