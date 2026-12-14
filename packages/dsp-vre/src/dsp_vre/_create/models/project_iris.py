"""The IRIs of the data models of one project on one server."""

from __future__ import annotations

from dataclasses import dataclass

from dsp_vre._create._iris import make_dsp_ontology_prefix
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName


@dataclass(frozen=True, kw_only=True)
class ProjectIris:
    """Builds the IRIs of the data models of one project on one server."""

    server: str
    shortcode: str

    def data_model(self, data_model: str) -> str:
        return self._prefix(data_model).rstrip("#")

    def name(self, name: ClassName | PropertyName) -> str:
        return f"{self._prefix(name.data_model)}{name.name}"

    def _prefix(self, data_model: str) -> str:
        return make_dsp_ontology_prefix(self.server, self.shortcode, data_model)
