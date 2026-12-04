"""Minimal data-model sketch: only the types that the construction comparison needs."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto


@dataclass(frozen=True, kw_only=True)
class Labels:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None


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
