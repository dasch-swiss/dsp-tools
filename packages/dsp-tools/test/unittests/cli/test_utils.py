import logging
import subprocess
from unittest.mock import Mock
from unittest.mock import patch

import pytest
import requests

from dsp_tools.cli.exceptions import DockerNotReachableError
from dsp_tools.cli.exceptions import DspApiNotReachableError
from dsp_tools.cli.exceptions import IngestNotReachableError
from dsp_tools.cli.utils import _check_api_health
from dsp_tools.cli.utils import _check_ingest_health
from dsp_tools.cli.utils import check_docker_health

DOCKER_STATS_CMD = ["docker", "stats", "--no-stream"]


@patch("dsp_tools.cli.utils.subprocess.run")
def test_check_docker_health_success(mock_run: Mock) -> None:
    mock_run.return_value = Mock(returncode=0, stderr="")

    check_docker_health()
    mock_run.assert_called_once_with(DOCKER_STATS_CMD, check=False, capture_output=True, text=True, timeout=10)


@patch("dsp_tools.cli.utils.subprocess.run")
def test_check_docker_health_nonzero_exit(mock_run: Mock) -> None:
    mock_run.return_value = Mock(returncode=1, stderr="Cannot connect to the Docker daemon\n")

    with pytest.raises(DockerNotReachableError) as exc_info:
        check_docker_health()

    assert "Exit code 1: Cannot connect to the Docker daemon" in exc_info.value.message


@patch("dsp_tools.cli.utils.subprocess.run")
def test_check_docker_health_timeout(mock_run: Mock) -> None:
    mock_run.side_effect = subprocess.TimeoutExpired(cmd=DOCKER_STATS_CMD, timeout=10)

    with pytest.raises(DockerNotReachableError) as exc_info:
        check_docker_health()

    assert "timed out after 10 seconds" in exc_info.value.message


@patch("dsp_tools.cli.utils.subprocess.run")
def test_check_docker_health_docker_not_installed(mock_run: Mock) -> None:
    mock_run.side_effect = FileNotFoundError(2, "No such file or directory", "docker")

    with pytest.raises(DockerNotReachableError) as exc_info:
        check_docker_health()

    assert "No such file or directory: 'docker'" in exc_info.value.message


@patch("requests.get")
def test_check_api_health_success(mock_get: Mock) -> None:
    mock_response = Mock()
    mock_response.ok = True
    mock_get.return_value = mock_response

    # Should not raise any exception
    _check_api_health("http://localhost:3333")
    mock_get.assert_called_once_with("http://localhost:3333/health", timeout=2)


@patch("requests.get")
def test_check_api_health_not_healthy_local(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 503
    mock_response.text = "Service temporarily unavailable"
    mock_get.return_value = mock_response

    with caplog.at_level(logging.ERROR):
        with pytest.raises(DspApiNotReachableError) as exc_info:
            _check_api_health("http://localhost:3333")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code == 503
    assert exc_info.value.response_text == "Service temporarily unavailable"
    mock_get.assert_called_once_with("http://localhost:3333/health", timeout=2)
    assert not caplog.records


@patch("requests.get")
def test_check_api_health_not_healthy_server(mock_get: Mock) -> None:
    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 400
    mock_response.text = "Bad Request"
    mock_get.return_value = mock_response

    with pytest.raises(DspApiNotReachableError) as exc_info:
        _check_api_health("https://api.dasch.swiss")

    assert exc_info.value.is_localhost is False
    assert exc_info.value.status_code == 400
    assert exc_info.value.response_text == "Bad Request"
    mock_get.assert_called_once_with("https://api.dasch.swiss/health", timeout=2)


@patch("requests.get")
def test_check_api_health_connection_error(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_get.side_effect = requests.exceptions.ConnectionError("Connection refused")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(DspApiNotReachableError) as exc_info:
            _check_api_health("http://localhost:3333")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code is None
    assert exc_info.value.response_text is None
    mock_get.assert_called_once_with("http://localhost:3333/health", timeout=2)
    assert len(caplog.records) == 1


@patch("requests.get")
def test_check_api_health_timeout(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_get.side_effect = requests.exceptions.Timeout("Request timed out")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(DspApiNotReachableError) as exc_info:
            _check_api_health("http://localhost:3333")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code is None
    assert exc_info.value.response_text is None
    mock_get.assert_called_once_with("http://localhost:3333/health", timeout=2)
    assert len(caplog.records) == 1


@patch("requests.get")
def test_check_ingest_health_success(mock_get: Mock) -> None:
    mock_response = Mock()
    mock_response.ok = True
    mock_get.return_value = mock_response

    _check_ingest_health("http://localhost:3333/ingest")
    mock_get.assert_called_once_with("http://localhost:3333/ingest/health", timeout=2)


@patch("requests.get")
def test_check_ingest_health_not_healthy_local(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 503
    mock_response.text = "Service temporarily unavailable"
    mock_get.return_value = mock_response

    with caplog.at_level(logging.ERROR):
        with pytest.raises(IngestNotReachableError) as exc_info:
            _check_ingest_health("http://localhost:3333/ingest")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code == 503
    assert exc_info.value.response_text == "Service temporarily unavailable"
    mock_get.assert_called_once_with("http://localhost:3333/ingest/health", timeout=2)
    assert not caplog.records
    msg = str(exc_info.value)
    assert "older than v41.0.0" in msg
    assert "asset folder or its temp folder" in msg
    assert "'uvx dsp-tools stop-stack'" in msg
    assert "'uvx dsp-tools start-stack'" in msg


@patch("requests.get")
def test_check_ingest_health_not_healthy_server(mock_get: Mock) -> None:
    mock_response = Mock()
    mock_response.ok = False
    mock_response.status_code = 400
    mock_response.text = "Bad Request"
    mock_get.return_value = mock_response

    with pytest.raises(IngestNotReachableError) as exc_info:
        _check_ingest_health("https://api.dasch.swiss/ingest")

    assert exc_info.value.is_localhost is False
    assert exc_info.value.status_code == 400
    assert exc_info.value.response_text == "Bad Request"
    mock_get.assert_called_once_with("https://api.dasch.swiss/ingest/health", timeout=2)


@patch("requests.get")
def test_check_ingest_health_connection_error(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_get.side_effect = requests.exceptions.ConnectionError("Connection refused")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(IngestNotReachableError) as exc_info:
            _check_ingest_health("http://localhost:3333/ingest")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code is None
    assert exc_info.value.response_text is None
    mock_get.assert_called_once_with("http://localhost:3333/ingest/health", timeout=2)
    assert len(caplog.records) == 1


@patch("requests.get")
def test_check_ingest_health_timeout(mock_get: Mock, caplog: pytest.LogCaptureFixture) -> None:
    mock_get.side_effect = requests.exceptions.Timeout("Request timed out")

    with caplog.at_level(logging.ERROR):
        with pytest.raises(IngestNotReachableError) as exc_info:
            _check_ingest_health("http://localhost:3333/ingest")

    assert exc_info.value.is_localhost is True
    assert exc_info.value.status_code is None
    assert exc_info.value.response_text is None
    mock_get.assert_called_once_with("http://localhost:3333/ingest/health", timeout=2)
    assert len(caplog.records) == 1


if __name__ == "__main__":
    pytest.main([__file__])
