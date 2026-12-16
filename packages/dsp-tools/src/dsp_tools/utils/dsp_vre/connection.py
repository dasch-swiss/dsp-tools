from dsp_tools.cli.args import ServerCredentials
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.utils.dsp_vre.errors import DspVreConnectionError
from dsp_vre import vre_results
from dsp_vre import vre_session


def get_session(creds: ServerCredentials) -> vre_session.Session:
    connection_attempt = vre_session.connect(server=creds.server, email=creds.user, password=creds.password)
    match connection_attempt:
        case vre_session.Connected():
            return connection_attempt.session
        case vre_results.Failure():
            msg = f"Failed to connect to server: {connection_attempt.to_string()}"
            raise DspVreConnectionError(msg)
        case _:
            raise UnreachableCodeError()
