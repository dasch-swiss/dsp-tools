from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session


def create(session: vre_session.Session, project: vre_project.Project) -> int:
    """Return the exit code. A project that exists is not an error."""
    result: vre_results.Result[vre_results.CreateProjectProblem] = vre_project.create_project(session, project=project)
    match result:
        case vre_results.Success():
            return 0
        case vre_results.Failure(problems=(vre_results.ProblemDetails(detail=vre_results.AlreadyExists()),)):
            print("The project exists.")
            return 0
        case vre_results.PartialSuccess(failed=problems) | vre_results.Failure(problems=problems):
            print_problems(problems)
            return 1


def print_problems(problems: tuple[vre_results.ProblemDetails[vre_results.ProblemType], ...]) -> None:
    """Print the problems of any operation: `ProblemType` is the union of all problem kinds."""
    for problem in vre_results.sort_problems(problems):
        print(problem.to_string())
