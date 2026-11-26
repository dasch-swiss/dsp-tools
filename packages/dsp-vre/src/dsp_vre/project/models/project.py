from __future__ import annotations

from dataclasses import dataclass

from dsp_vre.utils.cleaning import clean_and_turn_input_list_into_string_list


@dataclass(frozen=True, kw_only=True)
class NewProject:
    shortcode: str
    shortname: str
    longname: str
    keywords: list[str]
    descriptions: Descriptions

    @classmethod
    def new(
        cls, *, shortcode: str, shortname: str, longname: str, keywords: list[str], descriptions: Descriptions
    ) -> NewProject:
        cleaned_keywords = clean_and_turn_input_list_into_string_list(keywords)
        if len(cleaned_keywords) == 0:
            raise ValueError()  # TODO: make correct error
        return cls(
            shortcode=shortcode, shortname=shortname, longname=longname, keywords=keywords, descriptions=descriptions
        )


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
