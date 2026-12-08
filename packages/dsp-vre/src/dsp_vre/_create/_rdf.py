"""RDF constants and the JSON-LD serialisation for the requests that create a project."""

import json
from typing import Any

from rdflib import Graph
from rdflib import Namespace

KNORA_API_PREFIX = "http://api.knora.org/ontology/knora-api/v2#"
KNORA_API = Namespace(KNORA_API_PREFIX)

KNORA_ADMIN_PREFIX = "http://www.knora.org/ontology/knora-admin#"

SALSAH_GUI_PREFIX = "http://api.knora.org/ontology/salsah-gui/v2#"
SALSAH_GUI = Namespace(SALSAH_GUI_PREFIX)

KNORA_API_HAS_STILL_IMAGE_FILE_VALUE = f"{KNORA_API_PREFIX}hasStillImageFileValue"
KNORA_API_HAS_MOVING_IMAGE_FILE_VALUE = f"{KNORA_API_PREFIX}hasMovingImageFileValue"
KNORA_API_HAS_AUDIO_FILE_VALUE = f"{KNORA_API_PREFIX}hasAudioFileValue"
KNORA_API_HAS_DOCUMENT_FILE_VALUE = f"{KNORA_API_PREFIX}hasDocumentFileValue"
KNORA_API_HAS_TEXT_FILE_VALUE = f"{KNORA_API_PREFIX}hasTextFileValue"
KNORA_API_HAS_ARCHIVE_FILE_VALUE = f"{KNORA_API_PREFIX}hasArchiveFileValue"


def serialise_json(rdf_graph: Graph) -> list[dict[str, Any]]:
    graph_bytes = rdf_graph.serialize(format="json-ld", encoding="utf-8")
    json_graph: list[dict[str, Any]] = json.loads(graph_bytes)
    return json_graph
