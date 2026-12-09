from dsp_tools.error.exceptions import InternalError
from dsp_tools.error.exceptions import UserError


class ProjectJsonSchemaValidationError(UserError):
    def __init__(self, detail_msg: str) -> None:
        super().__init__(detail_msg)


class CircularOntologyDependencyError(UserError):
    """Class if a circular dependency was found in the ontology."""

    def __init__(self, dependency_location: str) -> None:
        msg = (
            f"A circular dependency of {dependency_location} was found in your project. "
            f"It is not possible for an ontology to have circular dependencies."
        )
        super().__init__(msg)


class DspAdminAccountNotInProjectFileError(UserError):
    """Class if the project file does not define the project admin account with admin rights."""


class HideDataOnTestOnProdServerError(UserError):
    """Class if the project file sets 'hide_data_on_test' to true for a prod-like server."""


class UnableToCreateProjectError(InternalError):
    """Class if a project cannot be created."""
