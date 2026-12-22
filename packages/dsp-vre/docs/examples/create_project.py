from dsp_vre import vre_project
from dsp_vre import vre_session


def create(session: vre_session.Session, project: vre_project.Project) -> None:
    """Create the project on the server. A problem raises an exception."""
    vre_project.create_project(session, project).expect()
