"""Sends the progress events of one step."""

from __future__ import annotations

from dsp_vre.models.results import ProgressEvent


def ignore_event(_: ProgressEvent) -> None:
    """The receiver of the events if the caller gives none."""
