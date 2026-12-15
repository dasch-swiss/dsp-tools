from dsp_tools.cli.args import ServerCredentials
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.utils.dsp_vre.errors import DspVreConnectionError
from dsp_vre.models.results import Failure
from dsp_vre.models.session import Connected
from dsp_vre.models.session import Session
from dsp_vre.session import connect


def get_session(creds: ServerCredentials) -> Session:
    connection_attempt = connect(server=creds.server, email=creds.user, password=creds.password)
    match connection_attempt:
        case Connected():
            return connection_attempt.session
        case Failure():
            msg = f"Failed to connect to server: {connection_attempt.to_string()}"
            raise DspVreConnectionError(msg)
        case _:
            raise UnreachableCodeError()
