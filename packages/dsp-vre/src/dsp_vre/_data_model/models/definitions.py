"""One class, one property or one cardinality: the part of a data model that has its own write."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from dsp_vre._data_model.models.properties import ControlledVocabularyProperty
from dsp_vre._data_model.models.properties import LinkProperty
from dsp_vre._data_model.models.properties import LinkToClassWithFileProperty
from dsp_vre._models.contexts import CardinalityContext

if TYPE_CHECKING:
    from dsp_vre._data_model.models.cardinality import Cardinality
    from dsp_vre._data_model.models.cardinality import CardinalityNumber
    from dsp_vre._data_model.models.classes import ResourceClass
    from dsp_vre._data_model.models.properties import IsPartOfProperty
    from dsp_vre._data_model.models.properties import Property
    from dsp_vre._data_model.models.properties import SeqnumProperty
    from dsp_vre._models.names import ClassName
    from dsp_vre._models.names import PropertyName
    from dsp_vre._models.refs import ExternalIri
    from dsp_vre._models.texts import Comment
    from dsp_vre._models.texts import Label


@dataclass(frozen=True, kw_only=True)
class ClassDefinition:
    """
    A class without its cardinalities and its visibility.
    `kind` tells the built-in super-class, which a class without a super-class of the project gets.
    """

    name: ClassName
    kind: type[ResourceClass]
    label: Label
    comment: Comment | None
    project_super_classes: tuple[ClassName, ...]
    external_mappings: tuple[ExternalIri, ...]

    @classmethod
    def from_class(cls, resource_class: ResourceClass) -> ClassDefinition:
        return cls(
            name=resource_class.name,
            kind=type(resource_class),
            label=resource_class.label,
            comment=resource_class.comment,
            project_super_classes=resource_class.project_super_classes,
            external_mappings=resource_class.external_mappings,
        )

    def as_context(self) -> ClassName:
        return self.name

    @property
    def data_model(self) -> str:
        return self.name.data_model

    @property
    def references(self) -> tuple[ClassName, ...]:
        """The items that must be on the server before the class."""
        return self.project_super_classes


@dataclass(frozen=True, kw_only=True)
class PropertyDefinition:
    """
    A property without its visibility.
    `kind` tells the type of the value, and the built-in super-property.
    `target` is the class that a link goes to. `None` for a link to each class and for a property that is no link.
    """

    name: PropertyName
    kind: type[Property | IsPartOfProperty | SeqnumProperty]
    label: Label
    comment: Comment | None
    subject_class: ClassName | None
    project_super_properties: tuple[PropertyName, ...]
    external_mappings: tuple[ExternalIri, ...]
    target: ClassName | None
    controlled_vocabulary: str | None

    @classmethod
    def from_property(cls, prop: Property) -> PropertyDefinition:
        return cls(
            name=prop.name,
            kind=type(prop),
            label=prop.label,
            comment=prop.comment,
            subject_class=prop.subject_class,
            project_super_properties=prop.project_super_properties,
            external_mappings=prop.external_mappings,
            target=prop.target_restriction if isinstance(prop, LinkProperty | LinkToClassWithFileProperty) else None,
            controlled_vocabulary=prop.controlled_vocabulary.name
            if isinstance(prop, ControlledVocabularyProperty)
            else None,
        )

    @classmethod
    def from_part_property(
        cls, prop: IsPartOfProperty | SeqnumProperty, *, target: ClassName | None = None
    ) -> PropertyDefinition:
        """A custom property of `part_of`. An `is_part_of` needs the `target`, because it is a link to this class."""
        return cls(
            name=prop.name,
            kind=type(prop),
            label=prop.label,
            comment=prop.comment,
            subject_class=None,
            project_super_properties=(),
            external_mappings=prop.external_mappings,
            target=target,
            controlled_vocabulary=None,
        )

    def as_context(self) -> PropertyName:
        return self.name

    @property
    def data_model(self) -> str:
        return self.name.data_model

    @property
    def references(self) -> tuple[ClassName | PropertyName, ...]:
        """The items of data models that must be on the server before the property."""
        classes = [x for x in (self.subject_class, self.target) if x is not None]
        return (*classes, *self.project_super_properties)


@dataclass(frozen=True, kw_only=True)
class CardinalityDefinition:
    """One property of a class, and the number of its values. The visibility of a cardinality is not supported yet."""

    class_name: ClassName
    property_name: PropertyName
    number: CardinalityNumber

    @classmethod
    def from_cardinality(cls, cardinality: Cardinality, *, class_name: ClassName) -> CardinalityDefinition:
        return cls(class_name=class_name, property_name=cardinality.property_name, number=cardinality.cardinality)

    def as_context(self) -> CardinalityContext:
        return CardinalityContext(class_name=self.class_name, property_name=self.property_name)

    @property
    def data_model(self) -> str:
        return self.class_name.data_model

    @property
    def references(self) -> tuple[ClassName | PropertyName, ...]:
        """The items that must be on the server before the cardinality."""
        return (self.class_name, self.property_name)


type Definition = ClassDefinition | PropertyDefinition | CardinalityDefinition
