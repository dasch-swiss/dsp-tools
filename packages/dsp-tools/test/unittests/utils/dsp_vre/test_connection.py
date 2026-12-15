from unittest.mock import Mock
from unittest.mock import patch

import pytest

from dsp_tools.cli.args import ServerCredentials
from dsp_tools.utils.dsp_vre.connection import get_session
from dsp_tools.utils.dsp_vre.errors import DspVreConnectionError
from dsp_vre.models.contexts import ServerContext
from dsp_vre.models.problem_types import BadCredentials
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import Failure
from dsp_vre.models.session import Connected
from dsp_vre.models.session import Session

MODULE = "dsp_tools.utils.dsp_vre.connection"
SERVER = "http://localhost:3333"
CREDS = ServerCredentials(user="root@example.com", password="test", server=SERVER)


def test_connected_gives_the_session() -> None:
    session = Session(server=SERVER, authentication=Mock())
    with patch(f"{MODULE}.connect", return_value=Connected(session=session)) as connect:
        assert get_session(CREDS) == session
    connect.assert_called_once_with(server=SERVER, email="root@example.com", password="test")


def test_failure_raises_with_the_problem() -> None:
    failure = Failure(problems=(ProblemDetails(detail=BadCredentials(), context=ServerContext(server=SERVER)),))
    with patch(f"{MODULE}.connect", return_value=failure):
        with pytest.raises(DspVreConnectionError, match=BadCredentials().to_string()):
            get_session(CREDS)
