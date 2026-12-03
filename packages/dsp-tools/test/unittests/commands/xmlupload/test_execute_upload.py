from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from rdflib import URIRef

from dsp_tools.commands.xmlupload.exceptions import XmlUploadInterruptedError
from dsp_tools.commands.xmlupload.execute_upload import _execute_one_resource_data_upload
from dsp_tools.commands.xmlupload.execute_upload import _execute_one_resource_upload
from dsp_tools.commands.xmlupload.iri_resolver import IriResolver
from dsp_tools.commands.xmlupload.models.bitstream_info import BitstreamInfo
from dsp_tools.commands.xmlupload.models.lookup_models import IRILookups
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileBitstream
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileMetadata
from dsp_tools.commands.xmlupload.models.processed.file_values import ProcessedFileValue
from dsp_tools.commands.xmlupload.models.processed.res import ProcessedResource
from dsp_tools.commands.xmlupload.models.upload_clients import AssetClient
from dsp_tools.commands.xmlupload.models.upload_state import UploadState
from dsp_tools.commands.xmlupload.upload_config import UploadConfig
from dsp_tools.error.custom_warnings import DspToolsUserWarning
from dsp_tools.utils.xml_parsing.models.parsed_resource import KnoraFileValueType
from dsp_vre.clients import ResourceClient
from dsp_vre.clients.exceptions import BadCredentialsError
from dsp_vre.clients.exceptions import DspApiRequestError
from dsp_vre.clients.exceptions import PermanentConnectionError
from dsp_vre.clients.request_utils import ResponseCodeAndText

RES_ID = "res_id"
RES_IRI = "http://iri/res_id"


@pytest.fixture
def resource() -> ProcessedResource:
    return ProcessedResource(
        res_id=RES_ID,
        type_iri="onto:Type",
        label="label",
        permissions=None,
        values=[],
        file_value=None,
    )


@pytest.fixture
def resource_with_file() -> ProcessedResource:
    metadata = ProcessedFileMetadata(
        license_iri="http://rdfh.ch/licenses/cc-by-4.0",
        copyright_holder="Test Author",
        authorships=["Test Author"],
    )
    processed_bitstream = ProcessedFileBitstream("test.jpg", RES_ID)
    file_value = ProcessedFileValue(
        value=processed_bitstream,
        value_type=KnoraFileValueType.STILL_IMAGE_FILE,
        metadata=metadata,
    )
    return ProcessedResource(
        res_id=RES_ID,
        type_iri="onto:Type",
        label="label",
        permissions=None,
        values=[],
        file_value=file_value,
    )


@pytest.fixture
def upload_state(resource: ProcessedResource) -> UploadState:
    return UploadState(
        pending_resources=[resource],
        pending_stash=None,
        config=UploadConfig(),
    )


@pytest.fixture
def resource_client() -> MagicMock:
    return MagicMock(spec=ResourceClient)


@pytest.fixture
def ingest_client() -> MagicMock:
    return MagicMock(spec=AssetClient)


@pytest.fixture
def iri_lookups() -> IRILookups:
    return IRILookups(
        project_iri=URIRef("http://rdfh.ch/projects/test"),
        id_to_iri=IriResolver(),
    )


@pytest.fixture(autouse=True)
def patch_sleep():
    with patch("dsp_vre.clients.request_utils.time.sleep"):
        yield


@pytest.fixture
def retries_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSP_VRE_NO_RETRY", raising=False)  # in CI, this variable suppresses the retrying mechanism


class TestExecuteOneUpload:
    def test_upload_no_file_value(
        self,
        resource: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.return_value = RES_IRI
        _execute_one_resource_upload(resource, upload_state, resource_client, ingest_client, iri_lookups)
        ingest_client.get_bitstream_info.assert_not_called()
        assert upload_state.iri_resolver.lookup == {RES_ID: RES_IRI}

    def test_upload_with_file_value(
        self,
        resource_with_file: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        ingest_client.get_bitstream_info.return_value = BitstreamInfo("internal.jpg")
        resource_client.post_resource.return_value = RES_IRI
        upload_state.pending_resources = [resource_with_file]
        _execute_one_resource_upload(resource_with_file, upload_state, resource_client, ingest_client, iri_lookups)
        assert upload_state.iri_resolver.lookup == {RES_ID: RES_IRI}

    def test_upload_ingest_returns_none(
        self,
        resource_with_file: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        ingest_client.get_bitstream_info.return_value = None
        upload_state.pending_resources = [resource_with_file]
        _execute_one_resource_upload(resource_with_file, upload_state, resource_client, ingest_client, iri_lookups)
        assert RES_ID in upload_state.failed_uploads

    def test_upload_ingest_permanent_connection_error(
        self,
        resource_with_file: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        ingest_client.get_bitstream_info.side_effect = PermanentConnectionError("conn err")
        upload_state.pending_resources = [resource_with_file]
        with pytest.raises(XmlUploadInterruptedError):
            _execute_one_resource_upload(resource_with_file, upload_state, resource_client, ingest_client, iri_lookups)

    def test_upload_ingest_keyboard_interrupt(
        self,
        resource_with_file: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        ingest_client.get_bitstream_info.side_effect = KeyboardInterrupt()
        upload_state.pending_resources = [resource_with_file]
        with pytest.raises(KeyboardInterrupt):
            with pytest.warns(DspToolsUserWarning):
                _execute_one_resource_upload(
                    resource_with_file, upload_state, resource_client, ingest_client, iri_lookups
                )

    def test_upload_data_permanent_connection_error(
        self,
        resource: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = PermanentConnectionError("conn err")
        with pytest.raises(XmlUploadInterruptedError):
            _execute_one_resource_upload(resource, upload_state, resource_client, ingest_client, iri_lookups)

    def test_upload_data_bad_credentials_halts_upload(
        self,
        resource: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = BadCredentialsError("token expired")
        with pytest.raises(BadCredentialsError):
            _execute_one_resource_upload(resource, upload_state, resource_client, ingest_client, iri_lookups)
        assert not upload_state.failed_uploads
        assert upload_state.pending_resources == [resource]

    def test_upload_ingest_bad_credentials_halts_upload(
        self,
        resource_with_file: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        ingest_client.get_bitstream_info.side_effect = BadCredentialsError("token expired")
        upload_state.pending_resources = [resource_with_file]
        with pytest.raises(BadCredentialsError):
            _execute_one_resource_upload(resource_with_file, upload_state, resource_client, ingest_client, iri_lookups)
        assert not upload_state.failed_uploads
        assert upload_state.pending_resources == [resource_with_file]

    def test_upload_keyboard_interrupt_in_tidy_up(
        self,
        resource: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.return_value = RES_IRI
        with patch(
            "dsp_tools.commands.xmlupload.execute_upload.tidy_up_resource_creation_idempotent",
            side_effect=[KeyboardInterrupt(), None],
        ) as mock_tidy:
            with pytest.raises(KeyboardInterrupt):
                with pytest.warns(DspToolsUserWarning):
                    _execute_one_resource_upload(resource, upload_state, resource_client, ingest_client, iri_lookups)
        assert mock_tidy.call_count == 2


class TestResourceDataUpload:
    def test_data_upload_success_first_try(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.return_value = RES_IRI
        result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result == RES_IRI
        assert resource_client.post_resource.call_count == 1

    def test_data_upload_non_retryable_failure(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.return_value = ResponseCodeAndText(400, "bad")
        result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result is None
        assert resource_client.post_resource.call_count == 1

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_retry_then_success(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = [DspApiRequestError("err", never_sent=True), RES_IRI]
        result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result == RES_IRI
        assert resource_client.post_resource.call_count == 2

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_does_not_log_traceback_twice(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = [DspApiRequestError("err", never_sent=True), RES_IRI]
        with patch("dsp_tools.commands.xmlupload.execute_upload.log_request_failure_and_sleep") as log_mock:
            _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        log_mock.assert_called_once_with("Connection Error", 0, exc_info=False)

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_retry_exhaustion(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = DspApiRequestError("err", never_sent=True)
        with pytest.raises(PermanentConnectionError):
            _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert resource_client.post_resource.call_count == 24

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_not_processed_503_is_retried_after_retry_after(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        refusal = ResponseCodeAndText(503, "", not_processed=True, retry_after=5.0)
        resource_client.post_resource.side_effect = [refusal, RES_IRI]
        with patch("dsp_tools.commands.xmlupload.execute_upload.log_request_failure_and_sleep") as log_mock:
            result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result == RES_IRI
        assert resource_client.post_resource.call_count == 2
        log_mock.assert_called_once_with("Transient Error", 0, exc_info=False, retry_after=5.0)

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_429_is_retried(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = [ResponseCodeAndText(429, ""), RES_IRI]
        result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result == RES_IRI
        assert resource_client.post_resource.call_count == 2

    @pytest.mark.usefixtures("retries_on")
    def test_data_upload_500_fails_the_resource_without_retry(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.return_value = ResponseCodeAndText(500, "please try again later")
        result = _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert result is None
        assert resource_client.post_resource.call_count == 1

    def test_data_upload_never_sent_without_retries_is_a_permanent_connection_error(
        self,
        resource: ProcessedResource,
        resource_client: MagicMock,
        iri_lookups: IRILookups,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv("DSP_VRE_NO_RETRY", "true")
        resource_client.post_resource.side_effect = DspApiRequestError("err", never_sent=True)
        with pytest.raises(PermanentConnectionError):
            _execute_one_resource_data_upload(resource, None, resource_client, iri_lookups)
        assert resource_client.post_resource.call_count == 1


@pytest.mark.usefixtures("retries_on")
class TestUnclearCreationOutcome:
    @pytest.mark.parametrize(
        "creation_result",
        [
            DspApiRequestError("reset after send"),
            ResponseCodeAndText(502, ""),
            ResponseCodeAndText(503, "", retry_after=5.0),
            ResponseCodeAndText(504, ""),
        ],
    )
    def test_upload_stops_and_keeps_the_resource_pending(
        self,
        creation_result: DspApiRequestError | ResponseCodeAndText,
        resource: ProcessedResource,
        upload_state: UploadState,
        resource_client: MagicMock,
        ingest_client: MagicMock,
        iri_lookups: IRILookups,
    ) -> None:
        resource_client.post_resource.side_effect = [creation_result, RES_IRI]
        with pytest.warns(DspToolsUserWarning):
            with pytest.raises(XmlUploadInterruptedError, match="It is unclear if the resource 'res_id' was created"):
                _execute_one_resource_upload(resource, upload_state, resource_client, ingest_client, iri_lookups)
        assert resource_client.post_resource.call_count == 1
        assert not upload_state.failed_uploads
        assert upload_state.pending_resources == [resource]
