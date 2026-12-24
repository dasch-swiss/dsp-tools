"""Names that vulture reports for this package alone, but that are used by dsp-tools or by Protocol implementations."""

from typing import Any

_: Any = None

# Protocol attributes: declared in a Protocol, set by the live client or read by dsp-tools.
_.id

# Client methods: declared in a Protocol, implemented by a live client, called by dsp-tools only.
_.get_all_list_iris_and_names
_.get_all_lists_and_nodes
_.get_knora_api
_.get_ontologies

# Test code: the attributes of a Mock, and the arguments that @patch injects.
_.return_value
_.side_effect
_.log_req
_.log_resp

# Test code: the attributes of a real requests.Response that a test builds by hand.
_.raw
