"""Data models: their factory and the operations. A project admin adds them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.data_model.models.classes import ResourceClass
    from dsp_vre.data_model.models.data_model import DataModel
    from dsp_vre.data_model.models.properties import Property
    from dsp_vre.permissions.models.visibility import FileVisibility
    from dsp_vre.permissions.models.visibility import Visibility
    from dsp_vre.refs import CardinalityRef
    from dsp_vre.refs import ClassRef
    from dsp_vre.refs import PropertyRef
    from dsp_vre.results import Result
    from dsp_vre.session import Session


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


def set_visibility(
    session: Session,
    *,
    shortcode: str,
    target: ClassRef | PropertyRef | CardinalityRef,
    visibility: Visibility,
) -> Result:
    """Set the visibility of an item of an existing data model. Applies to new data only."""
    raise NotImplementedError


def set_file_visibility(
    session: Session,
    *,
    shortcode: str,
    target: ClassRef,
    file_visibility: FileVisibility,
) -> Result:
    """Set the visibility of the files of a class with a file. Applies to new data only."""
    raise NotImplementedError
