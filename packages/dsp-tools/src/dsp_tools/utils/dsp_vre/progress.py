from collections.abc import Callable
from collections.abc import Iterator
from contextlib import contextmanager
from typing import NoReturn

from tqdm import tqdm
from yaspin.core import Yaspin

from dsp_tools.utils.spinners import get_default_spinner
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import ProgressEvent
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import Result
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success

type OnProgress = Callable[[ProgressEvent], None]

_STEP_TEXTS: dict[ProgressStep, str] = {
    ProgressStep.PROJECT: "Creating project",
    ProgressStep.LEGAL_SETTINGS: "Setting legal information",
    ProgressStep.CONTROLLED_VOCABULARIES: "Creating lists",
    ProgressStep.GROUPS: "Creating groups",
    ProgressStep.USERS: "Creating users",
    ProgressStep.MEMBERSHIPS: "Updating user information",
    ProgressStep.DATA_MODELS: "Creating ontologies",
    ProgressStep.CLASSES: "Creating classes",
    ProgressStep.PROPERTIES: "Creating properties",
    ProgressStep.CARDINALITIES: "Adding cardinalities",
    ProgressStep.PERMISSIONS: "Creating default permissions",
}


@contextmanager
def progress_display() -> Iterator[tuple[OnProgress, Callable[[Result], None]]]:
    """
    Show the progress of dsp-vre operations: give `on_progress` to the operation, then its result to `show_result`.
    A step with many items shows a progress bar, a step with one item a spinner.
    The events cannot tell if a step with one item succeeded: `show_result` ends the spinner with ✔ or ✘.
    """
    # The steps run one after the other: at most one bar or one spinner is open.
    bar: tqdm[NoReturn] | None = None
    spinner: Yaspin | None = None

    def on_progress(event: ProgressEvent) -> None:
        nonlocal bar, spinner
        match event:
            case StepStarted(step=step, total=total):
                # a step only starts after the step before succeeded
                if spinner:
                    spinner.ok("✔")
                    spinner = None
                if total == 1:
                    spinner = get_default_spinner(_STEP_TEXTS[step])
                    spinner.start()
                else:
                    bar = tqdm(total=total, desc=_STEP_TEXTS[step], dynamic_ncols=True)
            case ItemDone(done=done) if bar:
                bar.n = done
                bar.refresh()
            case StepFinished() if bar:
                bar.close()
                bar = None

    def show_result(result: Result) -> None:
        nonlocal spinner
        if not spinner:
            return
        if isinstance(result, Success):
            spinner.ok("✔")
        else:
            spinner.fail("✘")
        spinner = None

    try:
        yield on_progress, show_result
    finally:
        if bar:
            bar.close()
        if spinner:
            spinner.stop()
