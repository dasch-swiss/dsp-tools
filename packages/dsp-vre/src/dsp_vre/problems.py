"""Sort the problems."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from dsp_vre.models.problems import Problem


def sort_problems(problems: Sequence[Problem]) -> tuple[Problem, ...]:
    """Sort by location (project, data model, class, property or cardinality), then by problem type."""
    raise NotImplementedError
