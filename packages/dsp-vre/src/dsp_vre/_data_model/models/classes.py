"""The classes of a data model, one for each kind of file."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from dsp_vre._data_model.models.cardinality import Cardinality
from dsp_vre._data_model.models.properties import IsPartOfProperty
from dsp_vre._data_model.models.properties import SeqnumProperty
from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import tuple_type_error
from dsp_vre._models._type_check import type_error
from dsp_vre._models.names import ClassName
from dsp_vre._models.problem_types import DuplicateCardinality
from dsp_vre._models.problem_types import FileVisibilityOnPrivateClass
from dsp_vre._models.problem_types import LimitedViewNotAllowed
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.refs import ExternalIri
from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import validate_label_and_comment
from dsp_vre._permissions.models.visibility import FileVisibility
from dsp_vre._permissions.models.visibility import Visibility


@dataclass(frozen=True, kw_only=True)
class AudioClass:
    """
    A class for resources with an audio file. [`audio_class`][dsp_vre.vre_data_model.audio_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` for a private class. [`FileVisibility.PRIVATE`][dsp_vre.vre_permissions.FileVisibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class CompressedArchiveClass:
    """
    A class for resources with a compressed archive.
    [`compressed_archive_class`][dsp_vre.vre_data_model.compressed_archive_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` or [`FileVisibility.PUBLIC`][dsp_vre.vre_permissions.FileVisibility], and `None` for a private
            class. Other values give a problem.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class DocumentClass:
    """
    A class for resources with a document file. [`document_class`][dsp_vre.vre_data_model.document_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` or [`FileVisibility.PUBLIC`][dsp_vre.vre_permissions.FileVisibility], and `None` for a private
            class. Other values give a problem.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class PartOf:
    """
    The image is a part of a compound object, for example a page of a book.
    [`part_of(target=...)`][dsp_vre.vre_data_model.part_of] builds it.

    Without `is_part_of` and `seqnum`, the class uses `knora-api:isPartOf` and `knora-api:seqnum`.
    A custom property is a sub-property of them, with its own name, texts and mappings.
    The class gets the cardinality `ONE` for both properties, after its own cardinalities.

    Attributes:
        target: The class of the compound object. It must be a plain class.
        is_part_of: The custom link of the image to its compound object. Two image classes can share one custom
            link only if they have the same `target`.
        seqnum: The custom property for the position of the image in its compound object.
    """

    target: ClassName
    is_part_of: IsPartOfProperty | None = None
    seqnum: SeqnumProperty | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.target, ClassName, "target"),
            type_error(self.is_part_of, IsPartOfProperty | None, "is_part_of"),
            type_error(self.seqnum, SeqnumProperty | None, "seqnum"),
        ]
        raise_type_errors(self, errors)

    def custom_properties(self) -> tuple[IsPartOfProperty | SeqnumProperty, ...]:
        """
        The custom properties, without the ones of `knora-api`.

        Returns:
            `is_part_of` and `seqnum`, if they are not `None`.
        """
        return tuple(prop for prop in (self.is_part_of, self.seqnum) if prop is not None)

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the part-of relation.

        The problems of the custom properties, each with its own name as context.

        Returns:
            The problems of the custom properties. Empty if the custom properties are valid.
        """
        return tuple(problem for prop in self.custom_properties() for problem in prop.validate())


@dataclass(frozen=True, kw_only=True)
class ImageClass:
    """
    A class for resources with an image file. [`image_class`][dsp_vre.vre_data_model.image_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` for a private class. [`FileVisibility.PRIVATE`][dsp_vre.vre_permissions.FileVisibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.
        part_of: The compound object that the images of the class are a part of. Build it with
            [`part_of(target=...)`][dsp_vre.vre_data_model.part_of].
            It adds the cardinalities of its two properties. Do not give them in `cardinalities`.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None
    part_of: PartOf | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
            type_error(self.part_of, PartOf | None, "part_of"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        part_of_problems = () if self.part_of is None else self.part_of.validate()
        file_problems = _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )
        return _validate_shared(self) + file_problems + part_of_problems


@dataclass(frozen=True, kw_only=True)
class PlainClass:
    """
    A class for resources without a file. [`plain_class`][dsp_vre.vre_data_model.plain_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC

    def __post_init__(self) -> None:
        raise_type_errors(self, _shared_type_errors(self))

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self)


@dataclass(frozen=True, kw_only=True)
class TextClass:
    """
    A class for resources with a text file. [`text_class`][dsp_vre.vre_data_model.text_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` or [`FileVisibility.PUBLIC`][dsp_vre.vre_permissions.FileVisibility], and `None` for a private
            class. Other values give a problem.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=False, context=self.name
        )


@dataclass(frozen=True, kw_only=True)
class VideoClass:
    """
    A class for resources with a video file. [`video_class`][dsp_vre.vre_data_model.video_class] builds it.

    Attributes:
        name: The name of the class in its data model.
        label: The label of the class.
        comment: The comment of the class.
        project_super_classes: The classes of the project that the class inherits from.
            They replace the super-class of the factory. Give classes with the same type of file.
        external_mappings: The IRIs of classes outside DSP that match the class.
        cardinalities: The properties of the class, each with the number of its values. Give each property one time.
            The order is the display order.
        visibility: Who can see the resources of the class. [`Visibility.PRIVATE`][dsp_vre.vre_permissions.Visibility]
            also applies to the files.
        file_visibility: Who can see the files of the class. `None` gives them the visibility of the class.
            Give `None` for a private class. [`FileVisibility.PRIVATE`][dsp_vre.vre_permissions.FileVisibility] gives a
            [`NotSupportedYet`][dsp_vre.vre_results.NotSupportedYet] problem.
    """

    name: ClassName
    label: Label
    comment: Comment | None = None
    project_super_classes: tuple[ClassName, ...] = ()
    external_mappings: tuple[ExternalIri, ...] = ()
    cardinalities: tuple[Cardinality, ...] = ()
    visibility: Visibility = Visibility.PUBLIC
    file_visibility: FileVisibility | None = None

    def __post_init__(self) -> None:
        errors = [
            *_shared_type_errors(self),
            type_error(self.file_visibility, FileVisibility | None, "file_visibility"),
        ]
        raise_type_errors(self, errors)

    def as_context(self) -> ClassName:
        """
        The name is the context of this object.

        Returns:
            The context of the class in a problem or a result.
        """
        return self.name

    def validate(self) -> tuple[ProblemDetails, ...]:
        """
        Check the class.

        Returns:
            The problems of the class. Empty if the class is valid.
        """
        return _validate_shared(self) + _validate_file_visibility(
            self.visibility, self.file_visibility, limited_view_allowed=True, context=self.name
        )


type ResourceClass = (
    AudioClass | CompressedArchiveClass | DocumentClass | ImageClass | PlainClass | TextClass | VideoClass
)
"""
All kinds of classes, for `classes` of
[`create_or_skip_data_model`][dsp_vre.vre_data_model.create_or_skip_data_model].
"""


def _shared_type_errors(cls: ResourceClass) -> list[str | None]:
    """The type errors of the fields that all classes have."""
    return [
        type_error(cls.name, ClassName, "name"),
        type_error(cls.label, Label, "label"),
        type_error(cls.comment, Comment | None, "comment"),
        tuple_type_error(cls.project_super_classes, ClassName, "project_super_classes"),
        tuple_type_error(cls.external_mappings, ExternalIri, "external_mappings"),
        tuple_type_error(cls.cardinalities, Cardinality, "cardinalities"),
        type_error(cls.visibility, Visibility, "visibility"),
    ]


def _validate_shared(cls: ResourceClass) -> tuple[ProblemDetails, ...]:
    """
    The problems of the own name, the texts, the external mappings and the cardinalities, with the name as context.
    """
    context = cls.as_context()
    mapping_problems = tuple(problem for iri in cls.external_mappings for problem in iri.validate(context))
    return (
        cls.name.validate(context)
        + validate_label_and_comment(cls.label, cls.comment, context)
        + mapping_problems
        + _duplicate_cardinalities(cls.cardinalities, context)
    )


def _duplicate_cardinalities(cardinalities: tuple[Cardinality, ...], context: ClassName) -> tuple[ProblemDetails, ...]:
    """One problem for each property with more than one cardinality."""
    counts = Counter(cardinality.property_name for cardinality in cardinalities)
    return tuple(
        ProblemDetails(detail=DuplicateCardinality(property_name=name), context=context)
        for name, count in counts.items()
        if count > 1
    )


def _validate_file_visibility(
    visibility: Visibility,
    file_visibility: FileVisibility | None,
    *,
    limited_view_allowed: bool,
    context: ClassName,
) -> tuple[ProblemDetails, ...]:
    problems: list[ProblemDetails] = []
    if file_visibility is FileVisibility.LIMITED_VIEW and not limited_view_allowed:
        problems.append(ProblemDetails(detail=LimitedViewNotAllowed(), context=context))
    if visibility is Visibility.PRIVATE and file_visibility is not None:
        problems.append(
            ProblemDetails(detail=FileVisibilityOnPrivateClass(file_visibility=file_visibility), context=context)
        )
    return tuple(problems)
