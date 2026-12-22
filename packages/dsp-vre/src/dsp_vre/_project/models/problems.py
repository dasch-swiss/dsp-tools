"""The problems of the writes of this domain."""

from __future__ import annotations

from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected

type ProjectProblem = NotFound | MissingRight | Rejected
"""What can go wrong for one step that writes to a project."""
