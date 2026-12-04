"""Data models: their factory and the operations. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.data_model import DataModel
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.models.results import Result
    from dsp_vre.models.session import Session


def data_model(
    *,
    name: str,
    label: str,
    comment: str | None = None,
    classes: Sequence[ResourceClass] = (),
    properties: Sequence[Property] = (),
) -> DataModel:
    """Build a data model."""
    raise NotImplementedError


def add_data_model(
    session: Session,
    *,
    shortcode: str,
    data_models: DataModel | Sequence[DataModel],
) -> Result:
    """Add one or more data models to the project. Validates against the data models on the server first."""
    raise NotImplementedError
