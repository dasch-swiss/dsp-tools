"""
Problem handling with the API of today: `Success | PartialSuccess | Failure` and 27 problem kinds.

Run `uv run python today.py` in this folder. It handles the results of `samples.py` and prints the output.
"""

import sys
from collections.abc import Callable
from enum import StrEnum
from typing import assert_never

import samples

from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import BadCredentials
from dsp_vre.vre_results import CircularInheritance
from dsp_vre.vre_results import DataLicenseNotEnabled
from dsp_vre.vre_results import DuplicateCardinality
from dsp_vre.vre_results import DuplicateName
from dsp_vre.vre_results import EmptyText
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import FileVisibilityInPrivateProject
from dsp_vre.vre_results import FileVisibilityOnPrivateClass
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import InvalidRestrictedView
from dsp_vre.vre_results import InvalidShortcode
from dsp_vre.vre_results import IsPartOfWithSeveralTargets
from dsp_vre.vre_results import LimitedViewNotAllowed
from dsp_vre.vre_results import LinkTargetWithoutFile
from dsp_vre.vre_results import MissingLanguage
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import NotSupportedYet
from dsp_vre.vre_results import PartialSuccess
from dsp_vre.vre_results import PartOfPropertyInCardinalities
from dsp_vre.vre_results import PartOfTargetNotPlain
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProblemType
from dsp_vre.vre_results import RejectedByServer
from dsp_vre.vre_results import Result
from dsp_vre.vre_results import ServerUnreachable
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnresolvedReference
from dsp_vre.vre_results import UnsupportedByServer
from dsp_vre.vre_results import UserMismatch


class Category(StrEnum):
    """The caller invents its own categories. dsp-vre does not give them."""

    INPUT = "input"
    CONFLICT = "conflict"
    NOT_FOUND = "not found"
    SERVER = "server"


# --- Helpers that each caller writes -----------------------------------------------------------------------


def problems_of(result: Result) -> tuple[ProblemDetails, ...]:
    """The three classes keep the problems in fields with different names."""
    match result:
        case Success():
            return ()
        case PartialSuccess(failed=failed):
            return failed
        case Failure(problems=problems):
            return problems
        case _:
            assert_never(result)


def category_of(detail: ProblemType) -> Category:
    """
    Which kinds can each operation return? The signatures say `Result`, thus all 27 kinds.
    `assert_never` makes mypy fail if dsp-vre adds a kind. Each caller then changes this function.
    """
    match detail:
        case (
            InvalidFormat()
            | EmptyValue()
            | MissingLanguage()
            | EmptyText()
            | DuplicateName()
            | UnresolvedReference()
            | NotSupportedYet()
            | InvalidShortcode()
            | DataLicenseNotEnabled()
            | InvalidRestrictedView()
            | FileVisibilityOnPrivateClass()
            | FileVisibilityInPrivateProject()
            | CircularInheritance()
            | DuplicateCardinality()
            | LimitedViewNotAllowed()
            | PartOfTargetNotPlain()
            | PartOfPropertyInCardinalities()
            | IsPartOfWithSeveralTargets()
            | LinkTargetWithoutFile()
        ):
            return Category.INPUT
        case AlreadyExists() | UserMismatch():
            return Category.CONFLICT
        case NotFound():
            return Category.NOT_FOUND
        case ServerUnreachable() | RejectedByServer() | BadCredentials() | MissingRight() | UnsupportedByServer():
            return Category.SERVER
        case _:
            assert_never(detail)


def wrote_nothing(result: Result) -> bool:
    """`Failure` has no `created`. `Success` and `PartialSuccess` can have nothing created, and only skipped items."""
    match result:
        case Success(created=created, updated=updated) | PartialSuccess(created=created, updated=updated):
            return not created and not updated
        case Failure():
            return True
        case _:
            assert_never(result)


# --- Scenario 1: dsp-tools `create` ------------------------------------------------------------------------
# dsp-tools: `EXIT_CODE_PROJECT_ALREADY_EXISTS` and `UnableToCreateProjectError` (a `UserError`)
# in `dsp_tools.commands.create`. dsp-vre must not import `dsp_tools`, thus the example defines its own.

EXIT_CODE_PROJECT_ALREADY_EXISTS = 3


class UnableToCreateProjectError(Exception):
    """The project cannot be created."""


def create_project_step(result: Result, *, exit_if_exists: bool, ask_user: Callable[[], bool]) -> None:
    """The project exists: ask the user, or exit with code 3. Each other problem stops."""
    match result:
        case Success():
            return
        # Can `create_project` return a PartialSuccess? The signature does not say.
        case PartialSuccess(failed=problems) | Failure(problems=problems):
            if any(isinstance(problem.detail, AlreadyExists) for problem in problems):
                if exit_if_exists:
                    sys.exit(EXIT_CODE_PROJECT_ALREADY_EXISTS)
                if not ask_user():
                    sys.exit(1)
                return
            raise UnableToCreateProjectError("\n".join(problem.to_string() for problem in problems))
        case _:
            assert_never(result)


def later_create_step(step: str, result: Result) -> bool:
    """Show the problems of a later step and continue. Returns `False` if the step has problems."""
    match result:
        case Success(created=created, skipped=skipped):
            print(f"{step}: created {len(created)}, skipped {len(skipped)}.")
            return True
        case PartialSuccess(failed=problems) | Failure(problems=problems):
            print(f"{step}: problems:")
            print("\n".join(f"    {problem.to_string()}" for problem in problems))
            return False
        case _:
            assert_never(result)


# --- Scenario 2: set-up script, test server vs. prod server ------------------------------------------------


def check(result: Result, *, on_prod: bool) -> bool:
    """
    Returns `True` if the run continues.
    On prod, each problem stops. On test, only the problems of the server let the run continue.
    """
    problems = problems_of(result)
    if not problems:
        return True
    for problem in problems:
        print(f"    {problem.to_string()}")
    if on_prod or wrote_nothing(result):
        return False
    return all(category_of(problem.detail) == Category.SERVER for problem in problems)


# --- Scenario 3: `add_data_model`, a report for the user ---------------------------------------------------


def report_data_model(result: Result) -> None:  # noqa: PLR0912 (too many branches: 14 > 12)
    """
    Group the problems by what the user can do. Without the helpers above:
    match on the result, loop over the problems, match on the kind.
    """
    # `Failure` has no `skipped`, thus one `case` for each class.
    match result:
        case Success(created=created, skipped=skipped):
            print(f"Created {len(created)} items.")
            problems: tuple[ProblemDetails, ...] = ()
        case PartialSuccess(failed=problems, skipped=skipped):
            pass
        case Failure(problems=problems):
            skipped = ()
        case _:
            assert_never(result)

    by_category: dict[Category, list[ProblemDetails]] = {}
    for problem in problems:
        # Which of these kinds can `add_data_model` return? The signature does not say.
        match problem.detail:
            case (
                InvalidFormat()
                | EmptyValue()
                | MissingLanguage()
                | EmptyText()
                | DuplicateName()
                | UnresolvedReference()
                | NotSupportedYet()
                | InvalidShortcode()
                | DataLicenseNotEnabled()
                | InvalidRestrictedView()
                | FileVisibilityOnPrivateClass()
                | FileVisibilityInPrivateProject()
                | CircularInheritance()
                | DuplicateCardinality()
                | LimitedViewNotAllowed()
                | PartOfTargetNotPlain()
                | PartOfPropertyInCardinalities()
                | IsPartOfWithSeveralTargets()
                | LinkTargetWithoutFile()
            ):
                by_category.setdefault(Category.INPUT, []).append(problem)
            case AlreadyExists() | UserMismatch():
                by_category.setdefault(Category.CONFLICT, []).append(problem)
            case NotFound():
                by_category.setdefault(Category.NOT_FOUND, []).append(problem)
            case ServerUnreachable() | RejectedByServer() | BadCredentials() | MissingRight() | UnsupportedByServer():
                by_category.setdefault(Category.SERVER, []).append(problem)
            case _:
                assert_never(problem.detail)

    advice: dict[Category, str] = {
        Category.INPUT: "Correct the file and run again.",
        Category.CONFLICT: "Decide: keep the item on the server, or stop.",
        Category.NOT_FOUND: "Create the project first.",
        Category.SERVER: "Try again later, or check the access.",
    }
    for category, grouped in by_category.items():
        print(f"{category.capitalize()}: {advice[category]}")
        for problem in grouped:
            print(f"    {problem.to_string()}")
    if skipped:
        print("Skipped (exists on the server, not compared with the input):")
        for item in skipped:
            print(f"    {item.context.to_string()}")


# --- Run the scenarios on the samples ----------------------------------------------------------------------


def main() -> None:
    """Run the scenarios on the samples."""
    print("=== Scenario 1: dsp-tools create")
    create_project_step(samples.project_exists, exit_if_exists=False, ask_user=lambda: True)
    print("create_project: continue")
    print(f"add_data_model ok: {later_create_step('add_data_model', samples.data_model_partial_write)}")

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
