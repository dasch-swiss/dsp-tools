"""
Problem handling with the proposal of `docs/problem-handling.md`: one `Result`, problems grouped in 4 categories.

Run `uv run python proposal.py` in this folder. It handles the same results of `samples.py` as `today.py`.
"""

import sys
from collections.abc import Callable
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import chain

import samples

from dsp_vre import vre_results

# === STUBS: the part of dsp-vre. Not caller code. ==========================================================
# In the proposal, each kind is a subclass of its category. The stub sorts the real kinds with a lookup,
# because the real kinds have no category yet.

_INPUT = (
    vre_results.InvalidFormat,
    vre_results.EmptyValue,
    vre_results.MissingLanguage,
    vre_results.EmptyText,
    vre_results.DuplicateName,
    vre_results.UnresolvedReference,
    vre_results.NotSupportedYet,
    vre_results.InvalidShortcode,
    vre_results.DataLicenseNotEnabled,
    vre_results.InvalidRestrictedView,
    vre_results.FileVisibilityOnPrivateClass,
    vre_results.FileVisibilityInPrivateProject,
    vre_results.CircularInheritance,
    vre_results.DuplicateCardinality,
    vre_results.LimitedViewNotAllowed,
    vre_results.PartOfTargetNotPlain,
    vre_results.PartOfPropertyInCardinalities,
    vre_results.IsPartOfWithSeveralTargets,
    vre_results.LinkTargetWithoutFile,
)
_CONFLICT = (vre_results.AlreadyExists, vre_results.UserMismatch)
_NOT_FOUND = (vre_results.NotFound,)


@dataclass(frozen=True)
class ProblemGroups:
    """The problems of a result, one field for each category."""

    input: tuple[vre_results.ProblemDetails, ...] = ()
    conflict: tuple[vre_results.ProblemDetails, ...] = ()
    not_found: tuple[vre_results.ProblemDetails, ...] = ()
    server: tuple[vre_results.ProblemDetails, ...] = ()

    def __iter__(self) -> Iterator[vre_results.ProblemDetails]:
        return chain(self.input, self.conflict, self.not_found, self.server)

    def __len__(self) -> int:
        return sum(1 for _ in self)


@dataclass(frozen=True, kw_only=True)
class Result:
    """The outcome of one operation. `problems` is empty if all items are written or exist."""

    created: tuple[vre_results.CreatedItem, ...] = ()
    updated: tuple[vre_results.UpdatedItem, ...] = ()
    skipped: tuple[vre_results.SkippedItem, ...] = ()
    problems: ProblemGroups = ProblemGroups()

    @property
    def wrote_nothing(self) -> bool:
        return not self.created and not self.updated

    def to_string(self) -> str:
        sections = [
            ("Input", self.problems.input),
            ("Conflict", self.problems.conflict),
            ("Not found", self.problems.not_found),
            ("Server", self.problems.server),
        ]
        lines = []
        for title, problems in sections:
            if problems:
                lines.append(f"{title}:")
                lines.extend(f"    {problem.to_string()}" for problem in problems)
        if self.skipped:
            lines.append("Skipped (exists on the server, not compared with the input):")
            lines.extend(f"    {item.context.to_string()}" for item in self.skipped)
        return "\n".join(lines)


def from_today(result: vre_results.Result) -> Result:
    """Convert a result of today into the proposed `Result`, for the samples."""
    match result:
        case vre_results.Success(created=created, updated=updated, skipped=skipped):
            return Result(created=created, updated=updated, skipped=skipped)
        case vre_results.PartialSuccess(created=created, updated=updated, skipped=skipped, failed=failed):
            return Result(created=created, updated=updated, skipped=skipped, problems=_group(failed))
        case vre_results.Failure(problems=problems):
            return Result(problems=_group(problems))


def _group(problems: tuple[vre_results.ProblemDetails, ...]) -> ProblemGroups:
    return ProblemGroups(
        input=tuple(p for p in problems if isinstance(p.detail, _INPUT)),
        conflict=tuple(p for p in problems if isinstance(p.detail, _CONFLICT)),
        not_found=tuple(p for p in problems if isinstance(p.detail, _NOT_FOUND)),
        server=tuple(p for p in problems if not isinstance(p.detail, _INPUT + _CONFLICT + _NOT_FOUND)),
    )


# === CALLER CODE: compare this part with `today.py`. ======================================================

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
    create_project_step(from_today(samples.project_exists), exit_if_exists=False, ask_user=lambda: True)
    print("create_project: continue")
    ok = later_create_step("add_data_model", from_today(samples.data_model_partial_write))
    print(f"add_data_model ok: {ok}")

    for on_prod in (False, True):
        print(f"\n=== Scenario 2: set-up script, on_prod={on_prod}")
        for name, result in samples.SET_UP_SAMPLES.items():
            print(f"{name}:")
            print(f"  -> {'continue' if check(from_today(result), on_prod=on_prod) else 'stop'}")

    for name, result in samples.DATA_MODEL_SAMPLES.items():
        print(f"\n=== Scenario 3: report of {name}")
        report_data_model(from_today(result))


if __name__ == "__main__":
    main()
