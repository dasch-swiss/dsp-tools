from dsp_vre import vre_project
from dsp_vre import vre_results
from dsp_vre import vre_session


def create(session: vre_session.Session, project: vre_project.Project) -> None:
    """Create the project. If it exists, print its IRI. Each other problem raises an exception."""
    try:
        vre_project.create_project(session, project).expect()
    except vre_results.AlreadyExistsError as error:
        print(f"The project is on the server: {error.problem.iri}")
