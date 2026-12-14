from dsp_vre.clients.exceptions import DspVreInternalError
from dsp_vre.clients.exceptions import DspVreUserError


class CircularOntologyDependencyError(DspVreUserError):
    """Class if a circular dependency was found in the ontology."""

    def __init__(self, dependency_location: str) -> None:
        msg = (
            f"A circular dependency of {dependency_location} was found in your project. "
            f"It is not possible for an ontology to have circular dependencies."
        )
        super().__init__(msg)


class UnableToCreateProjectError(DspVreInternalError):
    """Class if a project cannot be created."""


class UnreachableCodeError(DspVreInternalError):
    """Class that is raised if certain code is not reachable."""

    def __init__(self, msg: str | None = None) -> None:
        if not msg:
            msg = "This error should be unreachable, some bug is in the code."
        super().__init__(msg)
