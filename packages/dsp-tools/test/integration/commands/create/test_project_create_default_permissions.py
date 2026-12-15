from unittest.mock import MagicMock

import pytest

from dsp_tools.commands.create.create_on_server.default_permissions import create_default_permissions
from dsp_tools.commands.create.models.parsed_project import DefaultPermissions
from dsp_tools.commands.create.models.parsed_project import GlobalLimitedViewPermission
from dsp_tools.commands.create.models.parsed_project import LimitedViewClasses
from dsp_tools.commands.create.models.parsed_project import ParsedPermissions
from dsp_tools.commands.create.models.server_project_info import CreatedIriCollection
from dsp_tools.utils.rdf_constants import KNORA_ADMIN_PREFIX
from dsp_tools.utils.rdf_constants import KNORA_API_HAS_AUDIO_FILE_VALUE
from dsp_tools.utils.rdf_constants import KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE
from dsp_tools.utils.rdf_constants import KNORA_API_HAS_STILL_IMAGE_FILE_VALUE
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.request_utils import ResponseCodeAndText
from test.unittests.commands.create.constants import ONTO_NAMESPACE_STR

STILL_IMAGE_IRI = f"{ONTO_NAMESPACE_STR}ImageResource"
MOVING_IMAGE_IRI = f"{ONTO_NAMESPACE_STR}VideoResource"
AUDIO_IRI = f"{ONTO_NAMESPACE_STR}AudioResource"

_ALL_FILE_VALUE_PROPS = {
    KNORA_API_HAS_STILL_IMAGE_FILE_VALUE,
    KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE,
    KNORA_API_HAS_AUDIO_FILE_VALUE,
}


@pytest.fixture
def mock_permissions_client() -> MagicMock:
    mock_client = MagicMock()
    mock_client.project_iri = "http://rdfh.ch/projects/test-project"
    mock_client.auth = MagicMock()
    mock_client.auth.server = "http://localhost:3333"

    # Mock successful API calls
    # Return a list with some existing DOAPs to avoid the logic issue in _delete_existing_doaps
    mock_client.get_project_doaps.return_value = [{"iri": "http://test.iri/existing-doap"}]
    mock_client.delete_doap.return_value = True
    mock_client.create_new_doap.return_value = True
    return mock_client


@pytest.fixture
def created_iris() -> CreatedIriCollection:
    return CreatedIriCollection(created_classes={STILL_IMAGE_IRI, MOVING_IMAGE_IRI, AUDIO_IRI})


def test_create_default_permissions_with_limited_view_all(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Test that limited_view: 'all' creates a DOAP without class restriction."""

    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=GlobalLimitedViewPermission.ALL,
        ),
        created_iris=created_iris,
    )

    assert result is True
    calls = mock_permissions_client.create_new_doap.call_args_list

    # Find the limited view DOAP calls (those with forProperty set to a file value prop)
    limited_view_calls = [c[0][0] for c in calls if c[0][0].get("forProperty") in _ALL_FILE_VALUE_PROPS]

    # There must be exactly 3 DOAPs: one per file value property
    assert len(limited_view_calls) == 3, f"Expected 3 limited_view DOAPs, got {len(limited_view_calls)}"
    props_used = {c["forProperty"] for c in limited_view_calls}
    assert props_used == _ALL_FILE_VALUE_PROPS

    for call in limited_view_calls:
        assert call["forResourceClass"] is None  # This is the key requirement
        assert call["forProject"] == "http://rdfh.ch/projects/test-project"
        expected_permissions = [
            {
                "additionalInformation": "http://www.knora.org/ontology/knora-admin#ProjectAdmin",
                "name": "CR",
                "permissionCode": None,
            },
            {
                "additionalInformation": "http://www.knora.org/ontology/knora-admin#ProjectMember",
                "name": "D",
                "permissionCode": None,
            },
            {
                "additionalInformation": "http://www.knora.org/ontology/knora-admin#KnownUser",
                "name": "RV",
                "permissionCode": None,
            },
            {
                "additionalInformation": "http://www.knora.org/ontology/knora-admin#UnknownUser",
                "name": "RV",
                "permissionCode": None,
            },
        ]
        assert call["hasPermissions"] == expected_permissions


def test_create_default_permissions_with_limited_view_specific_classes(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    limited_view = LimitedViewClasses(
        still_image={STILL_IMAGE_IRI},
        moving_image={MOVING_IMAGE_IRI},
        audio={AUDIO_IRI},
    )

    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=limited_view,
        ),
        created_iris=created_iris,
    )

    assert result is True

    calls = mock_permissions_client.create_new_doap.call_args_list
    limited_view_calls = [c[0][0] for c in calls if c[0][0].get("forProperty") in _ALL_FILE_VALUE_PROPS]

    assert len(limited_view_calls) == 3, f"Expected 3 limited_view DOAPs, got {len(limited_view_calls)}"

    prop_to_class = {c["forProperty"]: c["forResourceClass"] for c in limited_view_calls}
    assert prop_to_class[KNORA_API_HAS_STILL_IMAGE_FILE_VALUE] == STILL_IMAGE_IRI
    assert prop_to_class[KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE] == MOVING_IMAGE_IRI
    assert prop_to_class[KNORA_API_HAS_AUDIO_FILE_VALUE] == AUDIO_IRI


@pytest.mark.parametrize(
    ("classified_kwargs", "expected_prop", "expected_class"),
    [
        (
            {"still_image": {STILL_IMAGE_IRI}, "moving_image": set(), "audio": set()},
            KNORA_API_HAS_STILL_IMAGE_FILE_VALUE,
            STILL_IMAGE_IRI,
        ),
        (
            {"still_image": set(), "moving_image": {MOVING_IMAGE_IRI}, "audio": set()},
            KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE,
            MOVING_IMAGE_IRI,
        ),
        (
            {"still_image": set(), "moving_image": set(), "audio": {AUDIO_IRI}},
            KNORA_API_HAS_AUDIO_FILE_VALUE,
            AUDIO_IRI,
        ),
    ],
)
def test_create_default_permissions_with_single_media_type(
    mock_permissions_client: MagicMock,
    created_iris: CreatedIriCollection,
    classified_kwargs: dict[str, set[str]],
    expected_prop: str,
    expected_class: str,
) -> None:
    limited_view = LimitedViewClasses(**classified_kwargs)

    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=limited_view,
        ),
        created_iris=created_iris,
    )

    assert result is True

    calls = mock_permissions_client.create_new_doap.call_args_list
    limited_view_calls = [c[0][0] for c in calls if c[0][0].get("forProperty") in _ALL_FILE_VALUE_PROPS]

    assert len(limited_view_calls) == 1
    assert limited_view_calls[0]["forProperty"] == expected_prop
    assert limited_view_calls[0]["forResourceClass"] == expected_class


def test_create_default_permissions_no_overrule(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Test that default permissions work without any overrules."""
    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=GlobalLimitedViewPermission.NONE,
        ),
        created_iris=created_iris,
    )

    assert result is True

    # Should only create the basic default DOAP, no overrule DOAPs
    assert mock_permissions_client.create_new_doap.call_count == 1
    call = mock_permissions_client.create_new_doap.call_args_list[0]
    payload = call[0][0]
    assert "forProperty" not in payload  # Basic DOAP doesn't specify property
    assert "forResourceClass" not in payload  # Basic DOAP doesn't specify resource class
    assert payload["forProject"] == "http://rdfh.ch/projects/test-project"


def test_create_default_permissions_get_doaps_failure(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Test handling of get_project_doaps failures."""
    mock_permissions_client.get_project_doaps.return_value = ResponseCodeAndText(500, "Internal error")
    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=GlobalLimitedViewPermission.ALL,
        ),
        created_iris=created_iris,
    )
    assert result is False


def test_create_default_permissions_delete_doap_failure(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Test handling of delete_doap failures."""
    mock_permissions_client.delete_doap.side_effect = BadCredentialsError("No permission")
    with pytest.raises(BadCredentialsError):
        create_default_permissions(
            perm_client=mock_permissions_client,
            validated_permissions=ParsedPermissions(
                default_permissions=DefaultPermissions.PUBLIC,
                overrule_private=None,
                overrule_limited_view=GlobalLimitedViewPermission.ALL,
            ),
            created_iris=created_iris,
        )


def test_create_default_permissions_create_doap_failure(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Test handling of create_new_doap failures (returns ResponseCodeAndText on error)."""
    mock_permissions_client.create_new_doap.return_value = ResponseCodeAndText(400, "Bad request")
    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=None,
            overrule_limited_view=GlobalLimitedViewPermission.ALL,
        ),
        created_iris=created_iris,
    )

    assert result is False


def test_create_default_permissions_hide_data_on_test(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=[f"{ONTO_NAMESPACE_STR}privateProp"],
            overrule_limited_view=GlobalLimitedViewPermission.ALL,
            hide_data_on_test=True,
        ),
        created_iris=created_iris,
    )

    assert result is True
    mock_permissions_client.delete_doap.assert_called_once()
    calls = mock_permissions_client.create_new_doap.call_args_list
    assert len(calls) == 1
    groups = {perm["additionalInformation"] for perm in calls[0][0][0]["hasPermissions"]}
    assert groups == {f"{KNORA_ADMIN_PREFIX}ProjectAdmin", f"{KNORA_ADMIN_PREFIX}ProjectMember"}


def test_create_default_permissions_private_class_with_a_file_hides_the_file(
    mock_permissions_client: MagicMock, created_iris: CreatedIriCollection
) -> None:
    """Sipi uses only the permissions of the file value. A DOAP for the class alone does not apply to values."""
    result = create_default_permissions(
        perm_client=mock_permissions_client,
        validated_permissions=ParsedPermissions(
            default_permissions=DefaultPermissions.PUBLIC,
            overrule_private=[STILL_IMAGE_IRI],
            overrule_limited_view=GlobalLimitedViewPermission.NONE,
            private_file_values={STILL_IMAGE_IRI: KNORA_API_HAS_STILL_IMAGE_FILE_VALUE},
        ),
        created_iris=created_iris,
    )
    assert result is True
    payloads = [c[0][0] for c in mock_permissions_client.create_new_doap.call_args_list]
    private_doaps = [(p["forResourceClass"], p["forProperty"]) for p in payloads if p.get("forResourceClass")]
    assert private_doaps == [(STILL_IMAGE_IRI, None), (STILL_IMAGE_IRI, KNORA_API_HAS_STILL_IMAGE_FILE_VALUE)]
    file_doap = next(p for p in payloads if p.get("forProperty") == KNORA_API_HAS_STILL_IMAGE_FILE_VALUE)
    assert [x["name"] for x in file_doap["hasPermissions"]] == ["CR", "D"]
