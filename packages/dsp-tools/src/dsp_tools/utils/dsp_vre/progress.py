from collections.abc import Callable
from collections.abc import Iterator
from contextlib import contextmanager
from typing import NoReturn

from tqdm import tqdm
from yaspin.core import Yaspin

from dsp_tools.utils.spinners import get_default_spinner
from dsp_vre import vre_results

type OnProgress = Callable[[vre_results.ProgressEvent], None]

_STEP_TEXTS: dict[vre_results.ProgressStep, str] = {
    vre_results.ProgressStep.PROJECT: "Creating project",
    vre_results.ProgressStep.LEGAL_SETTINGS: "Setting legal information",
    vre_results.ProgressStep.CONTROLLED_VOCABULARIES: "Creating lists",
    vre_results.ProgressStep.GROUPS: "Creating groups",
    vre_results.ProgressStep.USERS: "Creating users",
    vre_results.ProgressStep.MEMBERSHIPS: "Updating user information",
    vre_results.ProgressStep.DATA_MODELS: "Creating ontologies",
    vre_results.ProgressStep.CLASSES: "Creating classes",
    vre_results.ProgressStep.PROPERTIES: "Creating properties",
    vre_results.ProgressStep.CARDINALITIES: "Adding cardinalities",
    vre_results.ProgressStep.PERMISSIONS: "Creating default permissions",
}


@contextmanager
def progress_display() -> Iterator[tuple[OnProgress, Callable[[vre_results.Result], None]]]:
    """
    Show the progress of dsp-vre operations: give `on_progress` to the operation, then its result to `show_result`.
    A step with many items shows a progress bar, a step with one item a spinner.
    The events cannot tell if a step with one item succeeded: `show_result` ends the spinner with ✔ or ✘.
    """
    # The steps run one after the other: at most one bar or one spinner is open.
    bar: tqdm[NoReturn] | None = None
    spinner: Yaspin | None = None

    def on_progress(event: vre_results.ProgressEvent) -> None:
        nonlocal bar, spinner
        match event:
            case vre_results.StepStarted(step=step, total=total):
                # a step only starts after the step before succeeded
                if spinner:
                    spinner.ok("✔")
                    spinner = None
                if total == 1:
                    spinner = get_default_spinner(_STEP_TEXTS[step])
                    spinner.start()
                else:
                    bar = tqdm(total=total, desc=_STEP_TEXTS[step], dynamic_ncols=True)
            case vre_results.ItemDone(done=done) if bar:
                bar.n = done
                bar.refresh()
            case vre_results.StepFinished() if bar:
                bar.close()
                bar = None

    def show_result(result: vre_results.Result) -> None:
        nonlocal spinner
        if not spinner:
            return
        if isinstance(result, vre_results.Success):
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
