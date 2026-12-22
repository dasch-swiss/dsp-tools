"""The project on the server, which some writes need."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ProjectHandle:
    """
    The known value of one project: `read_project` gives it, and a write that needs the IRI of the project takes it.
    `server` and `shortcode` say where the IRI is valid.
    """

    server: str
    shortcode: str
    iri: str
