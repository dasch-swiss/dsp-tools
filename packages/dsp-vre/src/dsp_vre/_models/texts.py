"""Multilingual texts: each is one text in one or more languages, a maximum of one translation for each language."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto
from typing import TYPE_CHECKING

from dsp_vre._models._type_check import raise_type_errors
from dsp_vre._models._type_check import type_error
from dsp_vre._models.problem_types import EmptyText
from dsp_vre._models.problem_types import MissingLanguage
from dsp_vre._models.problem_types import TextProblem
from dsp_vre._models.problems import ProblemDetails

if TYPE_CHECKING:
    from dsp_vre._models.contexts import Context


class Language(Enum):
    """
    The languages of a text.

    Attributes:
        EN: English.
        DE: German.
        FR: French.
        IT: Italian.
        RM: Romansh.
    """

    EN = auto()
    DE = auto()
    FR = auto()
    IT = auto()
    RM = auto()


@dataclass(frozen=True, kw_only=True)
class Label:
    """
    One text in one or more languages. `None` means no text in the language.

    Attributes:
        en: The text in English.
        de: The text in German.
        fr: The text in French.
        it: The text in Italian.
        rm: The text in Romansh.
    """

    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.en, str | None, "en"),
            type_error(self.de, str | None, "de"),
            type_error(self.fr, str | None, "fr"),
            type_error(self.it, str | None, "it"),
            type_error(self.rm, str | None, "rm"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[TextProblem], ...]:
        """
        Check the text.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the text. Empty if the text is valid.
        """
        return _validate_texts(self, "label", parent)


@dataclass(frozen=True, kw_only=True)
class Comment:
    """
    One text in one or more languages. `None` means no text in the language.

    Attributes:
        en: The text in English.
        de: The text in German.
        fr: The text in French.
        it: The text in Italian.
        rm: The text in Romansh.
    """

    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.en, str | None, "en"),
            type_error(self.de, str | None, "de"),
            type_error(self.fr, str | None, "fr"),
            type_error(self.it, str | None, "it"),
            type_error(self.rm, str | None, "rm"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[TextProblem], ...]:
        """
        Check the text.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the text. Empty if the text is valid.
        """
        return _validate_texts(self, "comment", parent)


@dataclass(frozen=True, kw_only=True)
class Description:
    """
    One text in one or more languages. `None` means no text in the language.

    Attributes:
        en: The text in English.
        de: The text in German.
        fr: The text in French.
        it: The text in Italian.
        rm: The text in Romansh.
    """

    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def __post_init__(self) -> None:
        errors = [
            type_error(self.en, str | None, "en"),
            type_error(self.de, str | None, "de"),
            type_error(self.fr, str | None, "fr"),
            type_error(self.it, str | None, "it"),
            type_error(self.rm, str | None, "rm"),
        ]
        raise_type_errors(self, errors)

    def validate(self, parent: Context | None = None) -> tuple[ProblemDetails[TextProblem], ...]:
        """
        Check the text.

        Args:
            parent: The context of the owner. The problems get it unchanged.

        Returns:
            The problems of the text. Empty if the text is valid.
        """
        return _validate_texts(self, "description", parent)


def validate_label_and_comment(
    label: Label, comment: Comment | None, context: Context
) -> tuple[ProblemDetails[TextProblem], ...]:
    """
    Check the label and the optional comment of an item.

    Args:
        label: The label of the item.
        comment: The comment of the item.
        context: The context of the item. The problems get it.

    Returns:
        The problems of the label and the comment. Empty if both are valid.
    """
    comment_problems = () if comment is None else comment.validate(context)
    return label.validate(context) + comment_problems


def _validate_texts(
    texts: Label | Comment | Description, field: str, parent: Context | None
) -> tuple[ProblemDetails[TextProblem], ...]:
    by_language = {
        Language.EN: texts.en,
        Language.DE: texts.de,
        Language.FR: texts.fr,
        Language.IT: texts.it,
        Language.RM: texts.rm,
    }
    present = {language: text for language, text in by_language.items() if text is not None}
    if not present:
        return (ProblemDetails(detail=MissingLanguage(field=field), context=parent),)
    return tuple(
        ProblemDetails(detail=EmptyText(field=field, language=language), context=parent)
        for language, text in present.items()
        if not text.strip()
    )
