import pickle

from dsp_tools.commands.xmlupload.models.file_upload_failure import FileUploadFailure
from dsp_tools.commands.xmlupload.models.upload_state import UploadState
from dsp_tools.commands.xmlupload.upload_config import UploadConfig
from dsp_vre.clients.ingest_error import IngestErrorDetails


def _state() -> UploadState:
    return UploadState(pending_resources=[], pending_stash=None, config=UploadConfig())


def test_failed_file_uploads_survive_pickling() -> None:
    state = _state()
    failure = FileUploadFailure("res", "a.jpg", IngestErrorDetails(500, "id", "code", "msg"))
    state.failed_file_uploads = (failure,)
    assert pickle.loads(pickle.dumps(state)).failed_file_uploads == (failure,)  # noqa: S301 (deserialization of untrusted data)


def test_state_pickled_without_failed_file_uploads_falls_back_to_empty_tuple() -> None:
    state = _state()
    state.failed_file_uploads = (FileUploadFailure("res", "a.jpg", IngestErrorDetails(None, None, None, "msg")),)
    del state.__dict__["failed_file_uploads"]
    assert pickle.loads(pickle.dumps(state)).failed_file_uploads == ()  # noqa: S301 (deserialization of untrusted data)
