"""The problems of the writes of this domain."""

from __future__ import annotations

from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected

type ControlledVocabularyProblem = NotFound | MissingRight | Rejected
"""What can go wrong for the creation of one controlled vocabulary or of one node."""
