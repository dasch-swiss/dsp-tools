"""The problems of the writes of this domain."""

from __future__ import annotations

from dsp_vre._core.models.problems import Conflict
from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import VisibilityMismatch

type DataModelProblem = NotFound | MissingRight | Rejected | Conflict | VisibilityMismatch
"""What can go wrong for one write into a data model. Only the write of a visibility gives
[`VisibilityMismatch`][dsp_vre.vre_results.VisibilityMismatch]."""

type DatedWriteProblem = NotFound | MissingRight | Rejected | Conflict
"""What can go wrong for one write that needs the version of the data model."""

type VisibilityProblem = NotFound | MissingRight | Rejected | VisibilityMismatch
"""What can go wrong for the write of one visibility."""
