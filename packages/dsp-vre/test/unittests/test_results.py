import inspect

import pytest

from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.set_up import set_up_project


def test_skipped_item_needs_a_part() -> None:
    with pytest.raises(TypeError):
        SkippedItem(context=ProjectContext(shortcode="0854"))  # type: ignore[call-arg]


def test_created_item_needs_a_part() -> None:
    with pytest.raises(TypeError):
        CreatedItem(context=ProjectContext(shortcode="0854"), iri="http://rdfh.ch/projects/0854")  # type: ignore[call-arg]


def test_a_step_starts_with_its_total() -> None:
    assert StepStarted(step=ProgressStep.CLASSES, total=2).total == 2


def test_an_item_done_counts_within_its_step() -> None:
    event = ItemDone(step=ProgressStep.CLASSES, done=1, total=2)
    assert (event.step, event.done, event.total) == (ProgressStep.CLASSES, 1, 2)


def test_a_step_finishes_without_counts() -> None:
    assert StepFinished(step=ProgressStep.CLASSES).step == ProgressStep.CLASSES


def test_set_up_project_skips_an_existing_project_by_default() -> None:
    parameter = inspect.signature(set_up_project).parameters["fail_if_project_exists"]
    assert parameter.default is False
