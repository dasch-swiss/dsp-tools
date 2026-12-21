"""
Problem handling with the proposal: a caller tells the user what to do for each type of problem.

Run `uv run python proposal.py` in this folder. The proposed API is in `proposal_stubs.py`.
"""

from proposal_stubs import ProblemGroups
from proposal_stubs import Result

from dsp_vre import vre_data_model
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import CreatedItem
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import ServerUnreachable


def report(result: Result) -> None:
    """Show each problem with what the user can do."""
    if not result.problems:
        print("No problems.")
        return
    for problem in result.problems.input:
        print(f"Correct the file: {problem.to_string()}")
    for problem in result.problems.conflict:
        print(f"Decide what to keep: {problem.to_string()}")
    for problem in result.problems.not_found:
        print(f"Create it first: {problem.to_string()}")
    for problem in result.problems.server:
        print(f"Try again later, or check the access: {problem.to_string()}")


# --- Sample: one problem of each type ----------------------------------------------------------------------
# The kinds are only needed to build the sample. The caller code above imports no kind.

BOOK = vre_data_model.names("biblio").cls("Book")

sample = Result(
    created=(CreatedItem(context=BOOK, iri="http://api.dasch.swiss/ontology/4123/biblio/v2#Book"),),
    problems=ProblemGroups(
        input=(ProblemDetails(detail=InvalidFormat(field="name", value="bib lio"), context=BOOK),),
        conflict=(ProblemDetails(detail=AlreadyExists(), context=ProjectContext(shortcode="4123")),),
        not_found=(ProblemDetails(detail=NotFound(), context=ProjectContext(shortcode="0801")),),
        server=(ProblemDetails(detail=ServerUnreachable(), context=None),),
    ),
)

if __name__ == "__main__":
    report(sample)
