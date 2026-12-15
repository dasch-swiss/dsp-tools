from dsp_tools.error.exceptions import UserError


class DspVreConnectionError(UserError):
    """Used when a connection through dsp-vre is not successful."""
