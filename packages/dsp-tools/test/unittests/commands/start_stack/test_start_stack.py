import importlib.resources
import json
import logging
import subprocess
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock
from unittest.mock import patch
from urllib.parse import urlparse

import pytest
import requests
import yaml
from jinja2 import Template
from requests import RequestException

from dsp_tools.cli.utils import LOCALHOST_API
from dsp_tools.commands.start_stack.exceptions import FusekiStartUpError
from dsp_tools.commands.start_stack.exceptions import StartStackInputError
from dsp_tools.commands.start_stack.start_stack import StackConfiguration
from dsp_tools.commands.start_stack.start_stack import StackHandler
from dsp_tools.commands.start_stack.start_stack import _get_port_files
from dsp_tools.commands.start_stack.start_stack import _read_env_var
from dsp_vre.clients.exceptions import PermanentConnectionError


@pytest.fixture
def latest_handler(tmp_path: Path) -> StackHandler:
    """StackHandler configured for latest_dev_version=True, with side effects bypassed."""
    return _make_handler(StackConfiguration(latest_dev_version=True), tmp_path)


def _make_handler(config: StackConfiguration, tmp_path: Path) -> StackHandler:
    """
    The real __init__ calls _get_url_prefix() (a network call) and creates directories
    under ~/.dsp-tools/. This helper bypasses __init__ and injects the private attributes
    directly, substituting tmp_path for the docker path to keep tests isolated.
    """
    with patch.object(StackHandler, "__init__", lambda _self, _cfg: None):
        handler = StackHandler.__new__(StackHandler)
        handler._StackHandler__stack_configuration = config  # type: ignore[attr-defined]
        handler._StackHandler__url_prefix = "https://raw.githubusercontent.com/dasch-swiss/dsp-api/main/"  # type: ignore[attr-defined]
        handler._StackHandler__docker_path_of_user = tmp_path  # type: ignore[attr-defined]
        handler._StackHandler__localhost_url = "http://localhost"  # type: ignore[attr-defined]
    return handler


class TestGetFusekiImageForLatest:
    def test_happy_path(self, latest_handler: StackHandler) -> None:
        good_compose = yaml.dump(
            {
                "services": {
                    "db": {"image": "daschswiss/apache-jena-fuseki:5.5.0-3"},
                    "api": {"image": "daschswiss/knora-api:latest"},
                }
            }
        )
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.text = good_compose
        with patch("requests.get", return_value=mock_response):
            result = latest_handler._get_fuseki_image_for_latest()
        assert result == "daschswiss/apache-jena-fuseki:5.5.0-3"

    def test_missing_db_key(self, latest_handler: StackHandler) -> None:
        compose_without_db = yaml.dump({"services": {"api": {"image": "daschswiss/knora-api:latest"}}})
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.text = compose_without_db
        with patch("requests.get", return_value=mock_response):
            with pytest.raises(StartStackInputError):
                latest_handler._get_fuseki_image_for_latest()

    def test_non_ok_response(self, latest_handler: StackHandler) -> None:
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        with patch("requests.get", return_value=mock_response):
            with pytest.raises(PermanentConnectionError):
                latest_handler._get_fuseki_image_for_latest()

    def test_request_exception(self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture) -> None:
        with patch("requests.get", side_effect=RequestException("connection failed")):
            with caplog.at_level(logging.ERROR):
                with pytest.raises(PermanentConnectionError):
                    latest_handler._get_fuseki_image_for_latest()
        assert len(caplog.records) == 1


class TestStartStack:
    def test_sipi_config_connection_error_logs_and_converts(
        self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture
    ) -> None:
        with patch.object(StackHandler, "_get_sipi_docker_config_lua", side_effect=requests.ConnectionError("boom")):
            with caplog.at_level(logging.ERROR):
                with pytest.raises(PermanentConnectionError):
                    latest_handler.start_stack()
        assert len(caplog.records) == 1


class TestWriteOverrideFile:
    def _write_initial_override(self, tmp_path: Path) -> None:
        override = {
            "services": {
                "api": {"image": "daschswiss/knora-api:latest"},
                "sipi": {"image": "daschswiss/knora-sipi:latest"},
                "db": {"image": "daschswiss/apache-jena-fuseki:latest"},
            }
        }
        (tmp_path / "docker-compose.override.yml").write_text(
            yaml.dump(override, default_flow_style=False, sort_keys=False), encoding="utf-8"
        )

    def test_only_db_is_changed(self, latest_handler: StackHandler, tmp_path: Path) -> None:
        self._write_initial_override(tmp_path)
        latest_handler._patch_fuseki_version_in_override_file("daschswiss/apache-jena-fuseki:5.5.0-3")
        result = yaml.safe_load((tmp_path / "docker-compose.override.yml").read_text(encoding="utf-8"))
        assert result["services"]["db"]["image"] == "daschswiss/apache-jena-fuseki:5.5.0-3"
        assert result["services"]["api"]["image"] == "daschswiss/knora-api:latest"
        assert result["services"]["sipi"]["image"] == "daschswiss/knora-sipi:latest"

    def test_file_location(self, latest_handler: StackHandler, tmp_path: Path) -> None:
        self._write_initial_override(tmp_path)
        latest_handler._patch_fuseki_version_in_override_file("daschswiss/apache-jena-fuseki:5.5.0-3")
        assert (tmp_path / "docker-compose.override.yml").exists()


class TestReadEnvVar:
    def test_returns_value_for_existing_key(self) -> None:
        content = "RELEASE=2026.05.01\nAPI=v35.8.1\nAPP=v13.3.0\nDB=5.5.0-3\n"
        assert _read_env_var(content, "API") == "v35.8.1"

    def test_skips_comment_and_blank_lines(self) -> None:
        content = "# Auto-managed header\n\n  \nAPI=v35.8.1\n"
        assert _read_env_var(content, "API") == "v35.8.1"

    def test_strips_surrounding_whitespace(self) -> None:
        content = "  API = v35.8.1  \n"
        assert _read_env_var(content, "API") == "v35.8.1"

    def test_raises_when_key_missing(self) -> None:
        with pytest.raises(StartStackInputError):
            _read_env_var("RELEASE=2026.05.01\nAPP=v13.3.0\n", "API")

    def test_raises_when_content_empty(self) -> None:
        with pytest.raises(StartStackInputError):
            _read_env_var("", "API")


class TestStartUpFuseki:
    def test_failure_logs_once_with_diagnostics_folded_into_message(
        self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture
    ) -> None:
        completed_process: subprocess.CompletedProcess[bytes] = subprocess.CompletedProcess(
            args=["docker", "compose"], returncode=1
        )
        with patch("dsp_tools.commands.start_stack.start_stack.subprocess.run", return_value=completed_process):
            with caplog.at_level(logging.ERROR):
                with pytest.raises(FusekiStartUpError) as exc_info:
                    latest_handler._start_up_fuseki()
        assert not caplog.records
        assert "Return code: 1" in str(exc_info.value)


class TestComposeFiles:
    @pytest.mark.parametrize(
        "config",
        [
            StackConfiguration(),
            StackConfiguration(latest_dev_version=True),
            StackConfiguration(custom_host="dsp.example.org"),
            StackConfiguration(latest_dev_version=True, custom_host="dsp.example.org"),
        ],
    )
    def test_fuseki_starts_with_the_same_compose_files_as_the_other_containers(
        self, config: StackConfiguration, tmp_path: Path
    ) -> None:
        """
        The override files change Fuseki too: its image or its ports.
        If Fuseki starts without them, start-stack cannot reach Fuseki on a custom host.
        """
        handler = _make_handler(config, tmp_path)
        completed_process: subprocess.CompletedProcess[bytes] = subprocess.CompletedProcess(args=[], returncode=0)
        with patch(
            "dsp_tools.commands.start_stack.start_stack.subprocess.run", return_value=completed_process
        ) as mock_run:
            handler._start_up_fuseki()
            handler._start_remaining_docker_containers()
        up_commands = [call.args[0] for call in mock_run.call_args_list if "up" in call.args[0]]
        fuseki_files, other_files = (_get_compose_files(cmd) for cmd in up_commands)
        assert fuseki_files == other_files
        assert ("docker-compose.override-localhost.yml" in fuseki_files) == (config.custom_host is None)
        assert ("docker-compose.override-host.yml" in fuseki_files) == (config.custom_host is not None)


def _get_compose_files(cmd: list[str]) -> list[str]:
    return [cmd[i + 1] for i, arg in enumerate(cmd) if arg == "-f"]


class TestLoadDataIntoRepo:
    def test_ttl_fetch_failure_logs_once_with_diagnostics_folded_into_message(
        self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture
    ) -> None:
        ttl_response = requests.Response()
        ttl_response.status_code = 503
        with patch("requests.get", return_value=ttl_response):
            with caplog.at_level(logging.ERROR):
                with pytest.raises(FusekiStartUpError) as exc_info:
                    latest_handler._load_data_into_repo()
        assert not caplog.records
        assert "Status: 503" in str(exc_info.value)

    def test_graph_post_failure_logs_once_with_diagnostics_folded_into_message(
        self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture
    ) -> None:
        ttl_response = requests.Response()
        ttl_response.status_code = 200
        ttl_response._content = b"@prefix : <http://example.org/> ."
        post_response = requests.Response()
        post_response.status_code = 500
        with patch("requests.get", return_value=ttl_response):
            with patch("requests.post", return_value=post_response):
                with caplog.at_level(logging.ERROR):
                    with pytest.raises(FusekiStartUpError) as exc_info:
                        latest_handler._load_data_into_repo()
        assert not caplog.records
        assert "Status: 500" in str(exc_info.value)


class TestCreateAdminUser:
    def test_failure_logs_once_with_diagnostics_folded_into_message(
        self, latest_handler: StackHandler, caplog: pytest.LogCaptureFixture
    ) -> None:
        post_response = requests.Response()
        post_response.status_code = 500
        with patch("requests.post", return_value=post_response):
            with caplog.at_level(logging.ERROR):
                with pytest.raises(FusekiStartUpError) as exc_info:
                    latest_handler._create_admin_user()
        assert not caplog.records
        assert "Status: 500" in str(exc_info.value)


class TestExecuteDockerSystemPrune:
    def test_non_interactive_skips_prune(
        self, latest_handler: StackHandler, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with patch("dsp_tools.commands.start_stack.start_stack.subprocess.run") as mock_run:
            with patch("dsp_tools.utils.interactive.stdin_is_interactive", return_value=False):
                latest_handler._execute_docker_system_prune()
        mock_run.assert_not_called()
        assert "--prune" in capsys.readouterr().out

    def test_interactive_yes_runs_prune(self, latest_handler: StackHandler) -> None:
        with patch("dsp_tools.commands.start_stack.start_stack.subprocess.run") as mock_run:
            with patch("dsp_tools.utils.interactive.stdin_is_interactive", return_value=True):
                with patch("builtins.input", return_value="y"):
                    latest_handler._execute_docker_system_prune()
        mock_run.assert_called_once()

    def test_interactive_no_skips_prune(self, latest_handler: StackHandler) -> None:
        with patch("dsp_tools.commands.start_stack.start_stack.subprocess.run") as mock_run:
            with patch("dsp_tools.utils.interactive.stdin_is_interactive", return_value=True):
                with patch("builtins.input", return_value="n"):
                    latest_handler._execute_docker_system_prune()
        mock_run.assert_not_called()


START_STACK_RESOURCES = importlib.resources.files("dsp_tools").joinpath("resources/start-stack")


def _read_compose(name: str = "docker-compose.yml") -> dict[str, Any]:
    """
    podman-compose before 1.4.0 reads the compose files with yaml.safe_load.
    yaml.safe_load fails on the Compose tags, for example !override.
    Thus, the tests read the compose files with yaml.safe_load too.
    """
    result: dict[str, Any] = yaml.safe_load(START_STACK_RESOURCES.joinpath(name).read_text(encoding="utf-8"))
    return result


def _render_compose_override_host(host: str) -> dict[str, Any]:
    template = START_STACK_RESOURCES.joinpath("docker-compose.override-host.j2").read_text(encoding="utf-8")
    result: dict[str, Any] = yaml.safe_load(Template(template).render(CUSTOM_HOST=host))
    return result


def _get_ports(compose: dict[str, Any]) -> dict[str, list[str]]:
    return {name: service["ports"] for name, service in compose["services"].items() if "ports" in service}


def test_base_compose_files_publish_no_ports() -> None:
    """
    Compose appends the ports of a later compose file to the ports of an earlier one.
    Thus, if docker-compose.yml published the ports on loopback, --custom-host could not remove them.
    """
    assert not _get_ports(_read_compose())
    assert not _get_ports(_read_compose("docker-compose.override.yml"))


def test_stack_publishes_the_ports_on_loopback_only() -> None:
    ports = [
        port for ports in _get_ports(_read_compose("docker-compose.override-localhost.yml")).values() for port in ports
    ]
    assert ports
    assert all(port.startswith("127.0.0.1:") for port in ports), ports


def test_stack_with_custom_host_publishes_the_same_ports_on_all_interfaces() -> None:
    localhost_ports = _get_ports(_read_compose("docker-compose.override-localhost.yml"))
    host_ports = _get_ports(_render_compose_override_host("dsp.example.org"))
    expected = {name: [port.removeprefix("127.0.0.1:") for port in ports] for name, ports in localhost_ports.items()}
    assert host_ports == expected


def test_stack_on_macos_and_windows_publishes_the_same_ports_on_ipv6_loopback() -> None:
    localhost_ports = _get_ports(_read_compose("docker-compose.override-localhost.yml"))
    ipv6_ports = _get_ports(_read_compose("docker-compose.override-localhost-ipv6.yml"))
    expected = {
        name: [port.replace("127.0.0.1:", "[::1]:", 1) for port in ports] for name, ports in localhost_ports.items()
    }
    assert ipv6_ports == expected


@pytest.mark.parametrize(
    ("custom_host", "platform", "expected"),
    [
        (None, "darwin", ["docker-compose.override-localhost.yml", "docker-compose.override-localhost-ipv6.yml"]),
        (None, "win32", ["docker-compose.override-localhost.yml", "docker-compose.override-localhost-ipv6.yml"]),
        (None, "linux", ["docker-compose.override-localhost.yml"]),
        ("dsp.example.org", "darwin", ["docker-compose.override-host.yml"]),
        ("dsp.example.org", "linux", ["docker-compose.override-host.yml"]),
    ],
)
def test_get_port_files(custom_host: str | None, platform: str, expected: list[str]) -> None:
    """
    On Linux, Docker cannot publish a port on ::1 if IPv6 is off, and start-stack would fail.
    macOS and Windows always have ::1.
    """
    assert _get_port_files(custom_host, platform) == expected


def _assert_stack_uses_one_host(compose: dict[str, Any], app_config: dict[str, Any], host: str) -> None:
    """
    DSP-API builds the ontology IRIs from its external host.
    DSP-APP and dsp-tools build the same IRIs from their server URL.
    If the hosts differ, the IRIs do not match, and DSP-API answers 400.
    DSP-API also builds the IIIF URLs from the external host of Sipi,
    and it sets the session cookie for its cookie domain. The browser uses both.
    """
    api_env = compose["services"]["api"]["environment"]
    sipi_env = compose["services"]["sipi"]["environment"]
    assert f"KNORA_WEBAPI_KNORA_API_EXTERNAL_HOST={host}" in api_env
    assert f"KNORA_WEBAPI_SIPI_EXTERNAL_HOST={host}" in api_env
    assert f"KNORA_WEBAPI_COOKIE_DOMAIN={host}" in api_env
    assert f"KNORA_WEBAPI_KNORA_API_EXTERNAL_HOST={host}" in sipi_env
    assert app_config["apiHost"] == host
    assert app_config["iiifHost"] == host
    assert app_config["ingestUrl"] == f"http://{host}:3333/ingest"


def test_stack_uses_the_host_of_the_cli_default() -> None:
    host = urlparse(LOCALHOST_API).hostname
    assert host == "localhost"
    compose = _read_compose()
    app_config = json.loads(START_STACK_RESOURCES.joinpath("dsp-app-config.json").read_text(encoding="utf-8"))
    _assert_stack_uses_one_host(compose, app_config, host)


def test_stack_with_custom_host_uses_the_custom_host() -> None:
    host = "dsp.example.org"
    app_template = START_STACK_RESOURCES.joinpath("dsp-app-config.override-host.j2").read_text(encoding="utf-8")
    compose = _render_compose_override_host(host)
    app_config = json.loads(Template(app_template).render(CUSTOM_HOST=host))
    _assert_stack_uses_one_host(compose, app_config, host)
