"""The problems of the writes of this domain."""

from __future__ import annotations

from dsp_vre._core.models.problems import MissingRight
from dsp_vre._core.models.problems import NotFound
from dsp_vre._core.models.problems import Rejected
from dsp_vre._core.models.problems import UserMismatch

type UserProblem = MissingRight | Rejected
"""What can go wrong for the creation of one user. Each operation adds what a user that exists means for it."""

type GroupProblem = NotFound | MissingRight | Rejected
"""What can go wrong for the creation of one custom group."""

type MembershipProblem = NotFound | UserMismatch | MissingRight | Rejected
"""What can go wrong for one part of a membership."""

type PermissionSettingsProblem = NotFound | MissingRight | Rejected
"""What can go wrong for one write of the permission settings."""
