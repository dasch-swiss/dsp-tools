"""Factories of the multilingual texts."""

from __future__ import annotations

from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Labels


def labels(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Labels:
    """Build labels."""
    return Labels(en=en, de=de, fr=fr, it=it, rm=rm)


def comments(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Comments:
    """Build comments."""
    return Comments(en=en, de=de, fr=fr, it=it, rm=rm)


def descriptions(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Descriptions:
    """Build descriptions."""
    return Descriptions(en=en, de=de, fr=fr, it=it, rm=rm)
