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
from dsp_vre.models.problem_types import UnresolvedReference
from dsp_vre.models.problems import ProblemDetails

if TYPE_CHECKING:
    from collections.abc import Container
    from collections.abc import Iterable

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.models.complete_input import ExistingItems
    from dsp_vre.models.complete_input import ProjectInput
    from dsp_vre.models.contexts import Context
    from dsp_vre.models.names import ClassName
    from dsp_vre.models.names import PropertyName


def check_complete_input(project_input: ProjectInput, *, existing: ExistingItems) -> tuple[ProblemDetails, ...]:
    """All problems across the items of the input. `existing` holds the items of the project on the server."""
    known = _known_items(project_input, existing)
    return tuple(problem for cls in project_input.classes for problem in _class_reference_problems(cls, known))


def _known_items(project_input: ProjectInput, existing: ExistingItems) -> ExistingItems:
    """The items of the input and the items on the server together."""
    input_classes = project_input.classes
    return replace(
        existing,
        data_models=existing.data_models | {dm.name for dm in project_input.data_models},
        plain_classes=existing.plain_classes | {c.name for c in input_classes if isinstance(c, PlainClass)},
        classes_with_file=existing.classes_with_file | {c.name for c in input_classes if not isinstance(c, PlainClass)},
        properties=existing.properties | {p.name for p in project_input.properties},
    )


def _class_reference_problems(cls: ResourceClass, known: ExistingItems) -> tuple[ProblemDetails, ...]:
    """The references of a class that do not resolve: data model, super classes, `part_of`, cardinalities."""
    context = cls.name
    known_classes = known.plain_classes | known.classes_with_file
    part_of = cls.part_of if isinstance(cls, ImageClass) else None
    class_refs = (*cls.project_super_classes, *([part_of] if part_of else []))
    return (
        _unresolved_data_model(context.data_model, known, context)
        + _unresolved_names(class_refs, known_classes, context)
        + _unresolved_names([c.property_name for c in cls.cardinalities], known.properties, context)
    )


def _unresolved_data_model(data_model: str, known: ExistingItems, context: Context) -> tuple[ProblemDetails, ...]:
    if data_model in known.data_models:
        return ()
    return (ProblemDetails(detail=UnresolvedReference(target=data_model), context=context),)


def _unresolved_names(
    refs: Iterable[ClassName | PropertyName], known: Container[ClassName | PropertyName], context: Context
) -> tuple[ProblemDetails, ...]:
    """One problem for each class or property name that is not known."""
    return tuple(
        ProblemDetails(detail=UnresolvedReference(target=ref.to_string()), context=context)
        for ref in refs
        if ref not in known
    )
