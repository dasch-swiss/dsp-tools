"""
Problem handling with the proposal of `docs/problem-handling.md`: one `Result`, problems grouped in 4 categories.

Run `uv run python proposal.py` in this folder. It handles the results of `proposal_samples.py`.
They are the results of `samples.py`, as the operations of the proposal return them.
The proposed API is in `proposal_stubs.py`.
"""

import sys
from collections.abc import Callable

import proposal_samples as samples
from proposal_stubs import Result

# --- Scenario 1: dsp-tools `create` ------------------------------------------------------------------------
# dsp-tools: `EXIT_CODE_PROJECT_ALREADY_EXISTS` and `UnableToCreateProjectError` (a `UserError`)
# in `dsp_tools.commands.create`. dsp-vre must not import `dsp_tools`, thus the example defines its own.

EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


class UnableToCreateProjectError(Exception):
    """The project cannot be created."""


def create_project_step(result: Result, *, exit_if_exists: bool, ask_user: Callable[[], bool]) -> None:
    """The project exists: ask the user, or exit with code 3. Each other problem stops."""
    if result.problems.conflict:
        if exit_if_exists:
            sys.exit(EXIT_CODE_PROJECT_ALREADY_EXISTS)
        if not ask_user():
            sys.exit(1)
        return
    if result.problems:
        raise UnableToCreateProjectError(result.to_string())


def later_create_step(step: str, result: Result) -> bool:
    """Show the problems of a later step and continue. Returns `False` if the step has problems."""
    if result.problems:
        print(f"{step}: problems:\n{result.to_string()}")
        return False
    print(f"{step}: created {len(result.created)}, skipped {len(result.skipped)}.")
    return True


# --- Scenario 2: set-up script, test server vs. prod server ------------------------------------------------


def check(result: Result, *, on_prod: bool) -> bool:
    """
    Returns `True` if the run continues.
    On prod, each problem stops. On test, only the problems of the server let the run continue.
    """
    if not result.problems:
        return True
    print(result.to_string())
    if on_prod or result.wrote_nothing:
        return False
    return len(result.problems.server) == len(result.problems)


# --- Scenario 3: `add_data_model`, a report for the user ---------------------------------------------------


def report_data_model(result: Result) -> None:
    """Show the problems by category, then tell the user what to do."""
    if not result.problems:
        print(f"Created {len(result.created)} items.")
    print(result.to_string())
    if result.problems.input:
        print("-> Correct the file and run again.")
    if result.problems.not_found:
        print("-> Create the project first.")
    if result.problems.server:
        print("-> Try again later, or check the access.")


# --- Run the scenarios on the samples ----------------------------------------------------------------------


def main() -> None:
    """Run the scenarios on the samples."""
    print("=== Scenario 1: dsp-tools create")
    create_project_step(samples.project_exists, exit_if_exists=False, ask_user=lambda: True)
    print("create_project: continue")
    ok = later_create_step("add_data_model", samples.data_model_partial_write)
    print(f"add_data_model ok: {ok}")

    for on_prod in (False, True):
        print(f"\n=== Scenario 2: set-up script, on_prod={on_prod}")
        for name, result in samples.SET_UP_SAMPLES.items():
            print(f"{name}:")
            print(f"  -> {'continue' if check(result, on_prod=on_prod) else 'stop'}")

    for name, result in samples.DATA_MODEL_SAMPLES.items():
        print(f"\n=== Scenario 3: report of {name}")
        report_data_model(result)


if __name__ == "__main__":
    main()
