from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session


def create(session: vre_session.Session, project: vre_project.Project) -> int:
    """Return the exit code. A project that exists is not an error."""
    match vre_project.create_project(session, project=project):
        case vre_results.SummarySuccess():
            return 0
        case vre_results.SummaryFailure(
            problems=(vre_results.ProblemDetails(detail=vre_results.ProjectAlreadyExists()),)
        ):
            print("The project exists.")
            return 0
        case vre_results.PartialSuccess(failed=problems) | vre_results.SummaryFailure(problems=problems):
            print_problems(problems)
            return 1


def print_problems(problems: tuple[vre_results.ProblemDetails, ...]) -> None:
    """Print the problems of an operation."""
    for problem in vre_results.sort_problems(problems):
        print(problem.to_string())
