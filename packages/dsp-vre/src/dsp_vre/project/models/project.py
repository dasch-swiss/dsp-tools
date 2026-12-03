from __future__ import annotations

from dataclasses import dataclass

from dsp_vre.permissions.models.legal_info import DataLegalInformation
from dsp_vre.permissions.models.legal_info import DataLicense
from dsp_vre.validation.validation_results import ValidationResult


@dataclass(kw_only=True)
class Project:
    shortcode: str
    shortname: str
    longname: str
    keywords: list[str]
    descriptions: Descriptions
    data_legal_info: DataLegalInformation | None = None

    @classmethod
    def new(
        cls, *, shortcode: str, shortname: str, longname: str, keywords: list[str], descriptions: Descriptions
    ) -> Project:
        return cls(
            shortcode=shortcode,
            shortname=shortname,
            longname=longname,
            keywords=keywords,
            descriptions=descriptions,
        )

    def add_data_legal_info(
        self, *, data_license: DataLicense, copyright_holder: str, default_authorship: set[str]
    ) -> Project:
        legal_info = DataLegalInformation().new(
            license=data_license,
            copyright_holder=copyright_holder,
            default_authorship=default_authorship,
        )
        self.data_legal_info = legal_info
        return self

    def validate(self) -> ValidationResult:
        pass
        # TODO: make validation code with correct result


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
        *,
        en: str | None = None,
        de: str | None = None,
        fr: str | None = None,
        it: str | None = None,
        rm: str | None = None,
    ) -> Descriptions:
        return cls(en=en, de=de, fr=fr, it=it, rm=rm)

    def valitdate(self) -> ValidationResult:
        pass  # TODO
