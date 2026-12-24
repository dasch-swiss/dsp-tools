"""
Problem handling today: a caller tells the user what to do for each type of problem.

Run `uv run python today.py` in this folder.
"""

from typing import assert_never

from dsp_vre import vre_data_model
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import BadCredentials
from dsp_vre.vre_results import CircularInheritance
from dsp_vre.vre_results import CreatedItem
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
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import RejectedByServer
from dsp_vre.vre_results import Result
from dsp_vre.vre_results import ServerUnreachable
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnresolvedReference
from dsp_vre.vre_results import UnsupportedByServer
from dsp_vre.vre_results import UserMismatch


def report(result: Result) -> None:
    """Show each problem with what the user can do."""
    match result:
        case Success():
            print("No problems.")
            return
        case PartialSuccess(failed=problems) | Failure(problems=problems):
            pass
        case _:
            assert_never(result)

    # The signature says `Result`, thus the caller handles all 27 kinds.
    for problem in problems:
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
                print(f"Correct the file: {problem.to_string()}")
            case AlreadyExists() | UserMismatch():
                print(f"Decide what to keep: {problem.to_string()}")
            case NotFound():
                print(f"Create it first: {problem.to_string()}")
            case ServerUnreachable() | RejectedByServer() | BadCredentials() | MissingRight() | UnsupportedByServer():
                print(f"Try again later, or check the access: {problem.to_string()}")
            case _:
                assert_never(problem.detail)


# --- Sample: one problem of each type ----------------------------------------------------------------------

BOOK = vre_data_model.names("biblio").cls("Book")

sample = PartialSuccess(
    created=(CreatedItem(context=BOOK, iri="http://api.dasch.swiss/ontology/4123/biblio/v2#Book"),),
    failed=(
        ProblemDetails(detail=InvalidFormat(field="name", value="bib lio"), context=BOOK),
        ProblemDetails(detail=AlreadyExists(), context=ProjectContext(shortcode="4123")),
        ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode="0801")),
        ProblemDetails(detail=ServerUnreachable(), context=None),
    ),
)

if __name__ == "__main__":
    report(sample)
