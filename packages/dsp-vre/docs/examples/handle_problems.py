from typing import assert_never

from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session

Done = vre_results.Created | vre_results.Written
ReportProblem = vre_results.AlreadyExists | vre_project.ProjectProblem


def create(session: vre_session.Session, project: vre_project.Project) -> int:
    """Return the exit code. A project that exists is not an error."""
    match vre_project.create_project(session, project):
        case vre_results.Success(value=report):
            return _handle_report(report)
        case vre_results.Failure(problem=problem):
            return _handle_failure(problem)


def _handle_report(report: vre_results.Report[Done, ReportProblem]) -> int:
    for problem in report.failed:
        if not isinstance(problem, vre_results.AlreadyExists):
            print(problem.to_string())
            return 1
        print("The project exists.")
    return 0


def _handle_failure(problem: vre_results.InvalidInput | vre_results.Stopped[Done, ReportProblem]) -> int:
    match problem:
        case vre_results.InvalidInput():
            print(problem.to_string())
        case vre_results.Stopped(report=report, cause=cause):
            print(f"The run stopped: {cause}")
            for entry in report.entries:
                print(entry.to_string())
        case _:
            assert_never(problem)
    return 1
