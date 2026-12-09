from dsp_tools.commands.create.exceptions import HideDataOnTestOnProdServerError
from dsp_tools.commands.create.models.parsed_project import ParsedPermissions
from dsp_tools.utils.data_formats.uri_util import is_prod_like_server


def check_hide_data_on_test_allowed(permissions: ParsedPermissions, server: str) -> None:
    """
    Check that 'hide_data_on_test' is not true on a prod-like server.

    Args:
        permissions: the parsed permissions of the project file
        server: the URL of the DSP server

    Raises:
        HideDataOnTestOnProdServerError: if 'hide_data_on_test' is true and the server is prod-like
    """
    if permissions.hide_data_on_test and is_prod_like_server(server):
        msg = (
            "The project file sets 'hide_data_on_test' to true. "
            "This is only allowed on test servers, because it hides the data for testing purposes only. "
            "Remove 'hide_data_on_test' or set it to false, and run the command again."
        )
        raise HideDataOnTestOnProdServerError(msg)
