"""Minimal data-model sketch: only the types that the construction comparison needs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto

from dsp_vre.validation.type_checks import check_tuple_of
from dsp_vre.validation.type_checks import check_type
from dsp_vre.validation.validation_results import Problem


@dataclass(frozen=True, kw_only=True)
class Labels:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        for lang, text in vars(self).items():
            check_type(text, (str, type(None)), f"Labels.{lang}")

    def validate(self) -> tuple[Problem, ...]:
        texts = {lang: text for lang, text in vars(self).items() if text is not None}
        if not texts:
            return (Problem(field="labels", message="Needs at least one language."),)
        return tuple(
            Problem(field=f"labels.{lang}", message="Must not be empty.")
            for lang, text in texts.items()
            if not text.strip()
        )


@dataclass(frozen=True, kw_only=True)
class ClassRef:
    data_model: str
    name: str


@dataclass(frozen=True, kw_only=True)
class PropertyRef:
    data_model: str
    name: str


class CardinalityNumber(Enum):
    ZERO_OR_ONE = auto()
    ONE = auto()
    ZERO_OR_MORE = auto()
    ONE_OR_MORE = auto()


@dataclass(frozen=True, kw_only=True)
class Cardinality:
    property: PropertyRef
    cardinality: CardinalityNumber


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    name: str
    labels: Labels
    cardinalities: tuple[Cardinality, ...] = ()

    def __post_init__(self) -> None:
        check_type(self.name, str, "PlainClass.name")
        check_type(self.labels, Labels, "PlainClass.labels")
        check_tuple_of(self.cardinalities, Cardinality, "PlainClass.cardinalities")

    def validate(self) -> tuple[Problem, ...]:
        """Check the rules that need only this class. `DataModel.validate()` checks the references."""
        label_problems = tuple(
            Problem(field=f"{self.name}.{p.field}", message=p.message) for p in self.labels.validate()
        )
        return label_problems + _duplicate_cardinalities(self.name, self.cardinalities)


def _duplicate_cardinalities(class_name: str, cards: tuple[Cardinality, ...]) -> tuple[Problem, ...]:
    names = [c.property.name for c in cards]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    return tuple(
        Problem(field=f"{class_name}.cardinalities", message=f"Property {n!r} has more than one cardinality.")
        for n in duplicates
    )


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    name: str
    labels: Labels
    cardinalities: tuple[Cardinality, ...] = ()
    part_of: ClassRef | None = None


@dataclass(frozen=True, kw_only=True)
class TextOneLineProperty:
    name: str
    labels: Labels


@dataclass(frozen=True, kw_only=True)
class LinkProperty:
    name: str
    labels: Labels
    target_restriction: ClassRef | None = None


type ResourceClass = PlainClass | ImageClass
type Property = TextOneLineProperty | LinkProperty


@dataclass(frozen=True, kw_only=True)
class DataModel:
    name: str
    label: str
    classes: tuple[ResourceClass, ...] = ()
    properties: tuple[Property, ...] = ()

    def validate(self) -> tuple[Problem, ...]:
        """Check the classes and the references inside this data model. The complete input checks the rest."""
        class_problems = tuple(p for cls in self.classes if isinstance(cls, PlainClass) for p in cls.validate())
        return class_problems + self._unknown_properties()

    def _unknown_properties(self) -> tuple[Problem, ...]:
        known = {p.name for p in self.properties}
        return tuple(
            Problem(
                field=f"{cls.name}.cardinalities", message=f"Property {c.property.name!r} is not in the data model."
            )
            for cls in self.classes
            for c in cls.cardinalities
            if c.property.data_model == self.name and c.property.name not in known
        )
