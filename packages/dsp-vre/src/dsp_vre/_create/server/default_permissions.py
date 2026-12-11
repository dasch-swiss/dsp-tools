import logging
import time
from collections.abc import Callable
from functools import partial

from dsp_vre._create._rdf import KNORA_ADMIN_PREFIX
from dsp_vre._create._rdf import KNORA_API_HAS_AUDIO_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE
from dsp_vre._create._rdf import KNORA_API_HAS_STILL_IMAGE_FILE_VALUE
from dsp_vre._create.exceptions import UnreachableCodeError
from dsp_vre._create.models.parsed_project import DefaultPermissions
from dsp_vre._create.models.parsed_project import GlobalLimitedViewPermission
from dsp_vre._create.models.parsed_project import LimitedViewClasses
from dsp_vre._create.models.parsed_project import ParsedPermissions
from dsp_vre._create.models.server_project_info import CreatedIriCollection
from dsp_vre.clients import PermissionsClient
from dsp_vre.clients.request_utils import ResponseCodeAndText
from dsp_vre.clients.request_utils import should_retry_request

logger = logging.getLogger(__name__)


def create_default_permissions(
    perm_client: PermissionsClient,
    validated_permissions: ParsedPermissions,
    created_iris: CreatedIriCollection,
) -> bool:
    logger.info("Processing default permissions:")
    if not _delete_existing_doaps(perm_client):
        logger.warning("Cannot delete the existing default permissions")
        return False
    if validated_permissions.hide_data_on_test:
        return _create_hidden_doap(perm_client)
    if not _create_new_doap(perm_client, validated_permissions.default_permissions):
        logger.warning("Cannot create default permissions")
        return False
    if not create_overrules(perm_client, validated_permissions, created_iris):
        return False
    logger.info("Default permissions have been set")
    return True


def replace_group_doaps(perm_client: PermissionsClient, default_permissions: DefaultPermissions) -> bool:
    """
    Deletes the DOAPs of the groups, then writes the DOAP of `ProjectMember`.
    The overrules of classes and properties stay.
    """
    doaps = perm_client.get_project_doaps()
    if isinstance(doaps, ResponseCodeAndText):
        return False
    for iri in (x["iri"] for x in doaps if x.get("forGroup")):
        if not _execute_with_retry_on_server_error(partial(perm_client.delete_doap, iri), f"delete_doap({iri})"):
            return False
    return _create_new_doap(perm_client, default_permissions)


def create_overrules(
    perm_client: PermissionsClient,
    validated_permissions: ParsedPermissions,
    created_iris: CreatedIriCollection,
) -> bool:
    """Creates only the overrule DOAPs. The other DOAPs of the project stay."""
    if (
        validated_permissions.overrule_private is not None
        or validated_permissions.overrule_limited_view != GlobalLimitedViewPermission.NONE
    ):
        if not _create_overrules(validated_permissions, perm_client, created_iris):
            logger.warning("Cannot create default permissions overrules")
            return False
    return True


def _create_hidden_doap(perm_client: PermissionsClient) -> bool:
    if not _create_new_doap(perm_client, DefaultPermissions.PRIVATE):
        logger.warning("Cannot create default permissions")
        return False
    msg = "Default permissions have been set to private, because 'hide_data_on_test' is true"
    logger.info(msg)
    return True


def _delete_existing_doaps(perm_client: PermissionsClient) -> bool:
    doaps = perm_client.get_project_doaps()
    if isinstance(doaps, ResponseCodeAndText):
        if should_retry_request(doaps):
            logger.info("Server error while requesting existing DOAPs, retrying after 10 seconds...")
            time.sleep(10)
            doaps = perm_client.get_project_doaps()
            if isinstance(doaps, ResponseCodeAndText):
                return False
        else:
            return False
    # Handle empty list case (no DOAPs to delete)
    if not doaps:
        return True
    # Delete each DOAP
    existing_doap_iris: list[str] = [x["iri"] for x in doaps]
    for iri in existing_doap_iris:
        # partial used here to avoid using an unbound loop variable (ruff: B023)
        result = _execute_with_retry_on_server_error(partial(perm_client.delete_doap, iri), f"delete_doap({iri})")
        # don't continue with the others, it's better to stop DOAP handling immediately, to avoid a mess
        if not result:
            return False
    return True


def _create_new_doap(perm_client: PermissionsClient, default_permissions: DefaultPermissions) -> bool:
    perm = [
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectAdmin", "name": "CR", "permissionCode": None},
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectMember", "name": "D", "permissionCode": None},
    ]
    if default_permissions == DefaultPermissions.PUBLIC:
        perm.append({"additionalInformation": f"{KNORA_ADMIN_PREFIX}KnownUser", "name": "V", "permissionCode": None})
        perm.append({"additionalInformation": f"{KNORA_ADMIN_PREFIX}UnknownUser", "name": "V", "permissionCode": None})

    payload = {
        "forGroup": f"{KNORA_ADMIN_PREFIX}ProjectMember",
        "forProject": perm_client.project_iri,
        "hasPermissions": perm,
    }

    return _execute_with_retry_on_server_error(lambda: perm_client.create_new_doap(payload), "create_new_doap")


def _create_overrules(
    validated_permissions: ParsedPermissions, perm_client: PermissionsClient, created_collection: CreatedIriCollection
) -> bool:
    overall_success = True
    if validated_permissions.overrule_private:
        success = _create_private_overrule(
            validated_permissions.overrule_private,
            validated_permissions.private_file_values,
            perm_client,
            created_collection,
        )
        if not success:
            overall_success = False

    match validated_permissions.overrule_limited_view:
        case GlobalLimitedViewPermission.NONE:
            pass
        case GlobalLimitedViewPermission.ALL | LimitedViewClasses():
            if not _handle_limited_view_overrule(validated_permissions.overrule_limited_view, perm_client):
                overall_success = False

    return overall_success


def _create_private_overrule(
    private_overrule: list[str],
    private_file_values: dict[str, str],
    perm_client: PermissionsClient,
    created_collection: CreatedIriCollection,
) -> bool:
    results = []
    props, cls = _separate_props_and_classes(private_overrule, created_collection)
    for p in props:
        results.append(_create_one_private_overrule(perm_client=perm_client, res_iri=None, prop_iri=p))
    for c in cls:
        results.append(_create_one_private_overrule(perm_client=perm_client, res_iri=c, prop_iri=None))
        # a DOAP for the class alone does not apply to its values: the file value needs its own
        if file_value := private_file_values.get(c):
            results.append(_create_one_private_overrule(perm_client=perm_client, res_iri=c, prop_iri=file_value))
    return all(results)


def _separate_props_and_classes(
    iris: list[str], created_collection: CreatedIriCollection
) -> tuple[list[str], list[str]]:
    props = [x for x in iris if x in created_collection.created_properties]
    cls = [x for x in iris if x in created_collection.created_classes]
    return props, cls


def _handle_limited_view_overrule(
    overrule_limited_view: GlobalLimitedViewPermission | LimitedViewClasses,
    perm_client: PermissionsClient,
) -> bool:
    overall_success = True
    match overrule_limited_view:
        case LimitedViewClasses():
            groups = [
                (KNORA_API_HAS_STILL_IMAGE_FILE_VALUE, overrule_limited_view.still_image),
                (KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE, overrule_limited_view.moving_image),
                (KNORA_API_HAS_AUDIO_FILE_VALUE, overrule_limited_view.audio),
            ]
            for prop_iri, iris in groups:
                for iri in sorted(iris):
                    if not _create_one_limited_view_overrule(perm_client, prop_iri, iri):
                        overall_success = False
        case GlobalLimitedViewPermission.ALL:
            for prop_iri in (
                KNORA_API_HAS_STILL_IMAGE_FILE_VALUE,
                KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE,
                KNORA_API_HAS_AUDIO_FILE_VALUE,
            ):
                if not _create_one_limited_view_overrule(perm_client, prop_iri, None):
                    overall_success = False
        case _:
            raise UnreachableCodeError(f"Unknown overrule_limited_view: {overrule_limited_view!s}")
    return overall_success


def _create_one_private_overrule(perm_client: PermissionsClient, res_iri: str | None, prop_iri: str | None) -> bool:
    perm = [
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectAdmin", "name": "CR", "permissionCode": None},
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectMember", "name": "D", "permissionCode": None},
    ]
    payload = {
        "forProperty": prop_iri,
        "forResourceClass": res_iri,
        "forProject": perm_client.project_iri,
        "hasPermissions": perm,
    }

    return _execute_with_retry_on_server_error(
        lambda: perm_client.create_new_doap(payload), f"create_private_overrule(res={res_iri}, prop={prop_iri})"
    )


def _create_one_limited_view_overrule(
    perm_client: PermissionsClient, file_value_prop_iri: str, class_iri: str | None
) -> bool:
    """
    This only makes sense for the knora-api:has*FileValue property of multimedia classes.
    To set it for all multimedia classes, use `class_iri=None`.
    """
    perm = [
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectAdmin", "name": "CR", "permissionCode": None},
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}ProjectMember", "name": "D", "permissionCode": None},
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}KnownUser", "name": "RV", "permissionCode": None},
        {"additionalInformation": f"{KNORA_ADMIN_PREFIX}UnknownUser", "name": "RV", "permissionCode": None},
    ]
    payload = {
        "forProperty": file_value_prop_iri,
        "forResourceClass": class_iri,
        "forProject": perm_client.project_iri,
        "hasPermissions": perm,
    }

    return _execute_with_retry_on_server_error(
        lambda: perm_client.create_new_doap(payload),
        f"create_limited_view_overrule(prop={file_value_prop_iri}, class_iri={class_iri})",
    )


def _execute_with_retry_on_server_error(
    operation: Callable[[], ResponseCodeAndText | bool],
    operation_name: str,
) -> bool:
    result = operation()
    # Check if result is ResponseCodeAndText (error case)
    if isinstance(result, ResponseCodeAndText):
        if should_retry_request(result):
            logger.warning(f"Server error encountered during {operation_name}, retrying after 10 seconds...")
            time.sleep(10)
            result = operation()
    return result is True
