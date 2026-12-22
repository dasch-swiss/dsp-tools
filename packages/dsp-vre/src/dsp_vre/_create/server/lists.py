import logging
import warnings

from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre.clients import AuthenticationClient
from dsp_vre.clients.client_warnings import DspVreUnexpectedStatusCodeWarning
from dsp_vre.clients.exceptions import FatalNonOkApiResponseCodeError
from dsp_vre.clients.list_client_live import ListGetClientLive

logger = logging.getLogger(__name__)


def get_existing_lists_on_server(shortcode: str, auth: AuthenticationClient) -> ListNameToIriLookup:
    client = ListGetClientLive(auth.server, shortcode)
    try:
        name2iri_dict = client.get_all_list_iris_and_names()
        return ListNameToIriLookup(name2iri_dict)
    except FatalNonOkApiResponseCodeError as e:
        logger.exception(e)
        warnings.warn(
            DspVreUnexpectedStatusCodeWarning(
                "Could not retrieve existing lists on server. "
                "We will not be able to create any properties that require a list that is not defined in the JSON."
            )
        )
        return ListNameToIriLookup({})
