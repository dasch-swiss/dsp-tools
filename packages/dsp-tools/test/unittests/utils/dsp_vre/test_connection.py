from unittest.mock import Mock
from unittest.mock import patch

import pytest

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.utils.dsp_vre.connection import get_session
from dsp_tools.utils.dsp_vre.errors import DspVreConnectionError
from dsp_vre import vre_results
from dsp_vre import vre_session

MODULE = "dsp_tools.utils.dsp_vre.connection"
SERVER = "http://localhost:3333"
CREDS = ServerCredentials(user="root@example.com", password="test", server=SERVER)


def test_connected_gives_the_session() -> None:
    session = vre_session.Session(server=SERVER, authentication=Mock())
    with patch(f"{MODULE}.vre_session.connect", return_value=vre_session.Connected(session=session)) as connect:
        assert get_session(CREDS) == session
    connect.assert_called_once_with(server=SERVER, email="root@example.com", password="test")


def test_failure_raises_with_the_problem() -> None:
    failure = vre_results.Failure(
        problems=(
            vre_results.ProblemDetails(
                detail=vre_results.BadCredentials(), context=vre_results.ServerContext(server=SERVER)
            ),
        )
    )
    with patch(f"{MODULE}.vre_session.connect", return_value=failure):
        with pytest.raises(DspVreConnectionError, match=vre_results.BadCredentials().to_string()):
            get_session(CREDS)
