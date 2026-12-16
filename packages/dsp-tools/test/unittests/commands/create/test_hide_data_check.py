import pytest

from dsp_tools.commands.create.exceptions import HideDataOnTestOnProdServerError
from dsp_tools.commands.create.hide_data_check import check_hide_data_on_test_allowed
from dsp_tools.commands.create.models.parsed_project import DefaultPermissions
from dsp_tools.commands.create.models.parsed_project import GlobalLimitedViewPermission
from dsp_tools.commands.create.models.parsed_project import ParsedPermissions

PROD_LIKE_SERVERS = ["https://api.dasch.swiss", "https://api.rdu.dasch.swiss", "https://api.stage.dasch.swiss"]
TEST_SERVERS = ["http://localhost:3333", "https://api.ls-test-server.dasch.swiss"]


def _permissions(hide_data_on_test: bool) -> ParsedPermissions:
    return ParsedPermissions(
        default_permissions=DefaultPermissions.PUBLIC,
        overrule_private=None,
        overrule_limited_view=GlobalLimitedViewPermission.NONE,
        hide_data_on_test=hide_data_on_test,
    )


@pytest.mark.parametrize("server", PROD_LIKE_SERVERS)
def test_hide_data_on_test_raises_on_prod_like_server(server: str) -> None:
    with pytest.raises(HideDataOnTestOnProdServerError, match="hide_data_on_test"):
        check_hide_data_on_test_allowed(_permissions(True), server)


@pytest.mark.parametrize("server", PROD_LIKE_SERVERS + TEST_SERVERS)
def test_hide_data_on_test_false_is_allowed_everywhere(server: str) -> None:
    check_hide_data_on_test_allowed(_permissions(False), server)


@pytest.mark.parametrize("server", TEST_SERVERS)
def test_hide_data_on_test_true_is_allowed_on_test_server(server: str) -> None:
    check_hide_data_on_test_allowed(_permissions(True), server)
