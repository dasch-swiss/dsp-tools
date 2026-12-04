"""Factories of the multilingual texts."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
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
    raise NotImplementedError


def comments(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Comments:
    """Build comments."""
    raise NotImplementedError


def descriptions(
    *,
    en: str | None = None,
    de: str | None = None,
    fr: str | None = None,
    it: str | None = None,
    rm: str | None = None,
) -> Descriptions:
    """Build descriptions."""
    raise NotImplementedError
