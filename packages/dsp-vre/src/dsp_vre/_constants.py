"""The IRIs of the server that several modules use. Each module imports them from here."""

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

# the built-in groups of the server
PROJECT_ADMIN = f"{KNORA_ADMIN_PREFIX}ProjectAdmin"
PROJECT_MEMBER = f"{KNORA_ADMIN_PREFIX}ProjectMember"
KNOWN_USER = f"{KNORA_ADMIN_PREFIX}KnownUser"
UNKNOWN_USER = f"{KNORA_ADMIN_PREFIX}UnknownUser"
SYSTEM_ADMIN = f"{KNORA_ADMIN_PREFIX}SystemAdmin"
SYSTEM_PROJECT = f"{KNORA_ADMIN_PREFIX}SystemProject"

LICENSE_PREFIX = "http://rdfh.ch/licenses/"
