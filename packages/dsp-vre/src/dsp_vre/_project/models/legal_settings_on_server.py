"""The legal settings as the server holds them, for the writes that keep or replace them."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class DataLegalSettings:
    """
    The legal settings of the data of a project. One request replaces all three.
    `None` and an empty tuple mean that the project has no value.
    The license is an IRI, so that a write can keep a license that `License` does not know.
    """

    license_iri: str | None = None
    copyright_holder: str | None = None
    default_authorship: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class LegalSettingsOnServer:
    """The licenses that the project enables for its files, as IRIs, and the settings of its data."""

    enabled_license_iris: tuple[str, ...] = ()
    data: DataLegalSettings = DataLegalSettings()
