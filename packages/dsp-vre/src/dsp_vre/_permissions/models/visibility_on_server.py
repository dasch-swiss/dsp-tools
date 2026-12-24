"""The place of the visibility of a project on the server, which the writes of the visibility need."""

from __future__ import annotations

from dataclasses import dataclass

from dsp_vre._project.models.handle import ProjectHandle


@dataclass(frozen=True, kw_only=True)
class VisibilityOnServer:
    """
    The known value of the visibility of one project: `read_visibility` gives it.
    `project` says where the IRIs are valid. An IRI is `None` if the project does not have the default permission.
    """

    project: ProjectHandle
    member_permission_iri: str | None = None
    admin_permission_iri: str | None = None
