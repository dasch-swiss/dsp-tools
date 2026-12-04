from __future__ import annotations

from dataclasses import dataclass

from dsp_vre.validation.validation_results import Problem


@dataclass(frozen=True, kw_only=True)
class Project:
    """The identity and description of a project. A system admin creates it."""

    shortcode: str
    shortname: str
    longname: str
    descriptions: Descriptions | None = None
    keywords: tuple[str, ...] = ()

    def validate(self) -> tuple[Problem, ...]:
        return self.descriptions.validate() if self.descriptions else ()


@dataclass(frozen=True, kw_only=True)
class Descriptions:
    en: str | None = None
    de: str | None = None
    fr: str | None = None
    it: str | None = None
    rm: str | None = None

    def validate(self) -> tuple[Problem, ...]:
        texts = {lang: text for lang, text in vars(self).items() if text is not None}
        if not texts:
            return (Problem(field="descriptions", message="Needs at least one language."),)
        return tuple(
            Problem(field=f"descriptions.{lang}", message="Must not be empty.")
            for lang, text in texts.items()
            if not text.strip()
        )
