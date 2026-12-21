"""Factories of the multilingual texts."""

from __future__ import annotations

from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label


def label(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Label:
    """
    Build a label: one text in one or more languages.

    Give at least one language. Leave out each language without a text.
    A text of only whitespace gives an [`EmptyText`][dsp_vre.vre_results.EmptyText] problem.

    Args:
        en: English.
        de: German.
        fr: French.
        it: Italian.
        rm: Romansh.

    Returns:
        The label.
    """
    return Label(en=en, de=de, fr=fr, it=it, rm=rm)


def comment(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Comment:
    """
    Build a comment: one text in one or more languages.

    Give at least one language. Leave out each language without a text.
    A text of only whitespace gives an [`EmptyText`][dsp_vre.vre_results.EmptyText] problem.

    Args:
        en: English.
        de: German.
        fr: French.
        it: Italian.
        rm: Romansh.

    Returns:
        The comment.
    """
    return Comment(en=en, de=de, fr=fr, it=it, rm=rm)


def description(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Description:
    """
    Build a description: one text in one or more languages.

    Give at least one language. Leave out each language without a text.
    A text of only whitespace gives an [`EmptyText`][dsp_vre.vre_results.EmptyText] problem.

    Args:
        en: English.
        de: German.
        fr: French.
        it: Italian.
        rm: Romansh.

    Returns:
        The description.
    """
    return Description(en=en, de=de, fr=fr, it=it, rm=rm)
