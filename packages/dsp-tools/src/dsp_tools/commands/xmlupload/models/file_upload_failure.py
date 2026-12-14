from dataclasses import dataclass

from dsp_vre.clients.ingest_error import IngestErrorDetails


@dataclass(frozen=True)
class FileUploadFailure:
    """
    A file that could not be uploaded to the ingest service.

    Attributes:
        res_id: ID of the resource that the file belongs to
        filepath: path of the file, as written in the XML file
        details: what the ingest service answered, or why there was no answer
    """

    res_id: str
    filepath: str
    details: IngestErrorDetails

    def describe(self) -> str:
        """
        Describes the failure in one line, with the error ID and the code if they exist.

        Returns:
            The description
        """
        label = self.details.label()
        label_part = f" {label}" if label else ""
        return (
            f"Upload failed for file '{self.filepath}' of resource '{self.res_id}'{label_part}: {self.details.message}"
        )
