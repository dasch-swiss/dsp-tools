from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class NewProject:
    shortcode: str
    shortname: str
    longname: str
    descriptions: list[Descriptions]
    keywords: list[str]


@dataclass(frozen=True, kw_only=True)
class Descriptions:
    en: str | None
    de: str | None
    fr: str | None
    it: str | None
    rm: str | None

    @classmethod
    def new(
        cls,
        en: str | None = None,
        de: str | None = None,
        fr: str | None = None,
        it: str | None = None,
        rm: str | None = None,
    ) -> Descriptions:
        return cls(en=en, de=de, fr=fr, it=it, rm=rm)
