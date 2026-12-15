from dataclasses import dataclass
from dataclasses import field
from pathlib import Path

import pandas as pd

from dsp_tools.commands.ingest_xmlupload.csv_files import failed_files_csv_path
from dsp_tools.commands.ingest_xmlupload.csv_files import mapping_csv_path
from dsp_vre.clients.ingest_error import FailedIngestFile

separator = "\n    "
list_separator = "\n    - "


@dataclass(frozen=True)
class IngestInformation:
    """
    This class stores the information about the mapping of ids provided by the dsp-ingest service
    and the filepaths used in the XML file.

    Attributes:
        unused_mediafiles: Files in the mapping that the XML file does not reference
        mediafiles_no_id: Resource ID and filepath of the files that are neither in the mapping
            nor in the list of the files that failed on the server
        mediafiles_failed: Resource ID and details of the files that failed on the server
        shortcode: Shortcode of the project, which is part of the names of the mapping and the failed-files CSV
        failed_files_csv_was_read: False if the failed-files CSV does not exist or is malformed
    """

    unused_mediafiles: list[str]
    mediafiles_no_id: list[tuple[str, str]]
    mediafiles_failed: list[tuple[str, FailedIngestFile]]
    shortcode: str
    failed_files_csv_was_read: bool
    maximum_prints: int = 20
    csv_directory_path: Path = field(default=Path.cwd())
    unused_mediafiles_csv: str = "UnusedMediaUploaded.csv"
    mediafiles_no_id_csv: str = "FilesNotInMapping.csv"

    def ok_msg(self) -> str | None:
        """
        This function checks if no media was unused or not uploaded.
        If that is the case it returns the message,
        if not, it ends without an effect.

        Returns:
            Message if all went well.
        """
        if not self.unused_mediafiles and not self.mediafiles_no_id and not self.mediafiles_failed:
            return (
                "All multimedia files referenced in the XML file were uploaded through dsp-ingest.\n"
                "All multimedia files uploaded through dsp-ingest were referenced in the XML file."
            )
        return None

    def execute_error_protocol(self) -> str:
        """
        This function generates the user message and saves a file with the information
        if a lot of resources are affected.

        Returns:
            User message
        """
        self._save_csv_if_applicable()
        return self._get_error_msg()

    def _get_error_msg(self) -> str:
        msg_list = [
            "The upload cannot continue as there are problems with the multimedia files referenced in the XML.",
        ]
        if has_msg := self._get_unused_mediafiles_msg():
            msg_list.append(has_msg)
        if has_msg := self._get_mediafiles_no_id_msg():
            msg_list.append(has_msg)
        if has_msg := self._get_mediafiles_failed_msg():
            msg_list.append(has_msg)
        return separator.join(msg_list)

    def _get_mediafiles_no_id_msg(self) -> str | None:
        mapping_csv = mapping_csv_path(self.shortcode)
        failed_csv = failed_files_csv_path(self.shortcode)
        if self.failed_files_csv_was_read:
            explanation = (
                f"which are neither in '{mapping_csv}' nor in '{failed_csv}'. They were not uploaded through dsp-ingest"
            )
        else:
            explanation = (
                f"which are not in '{mapping_csv}'. "
                "Either they were not uploaded through dsp-ingest, or they failed on the server. "
                f"'{failed_csv}' is missing or malformed, so dsp-tools cannot tell the two cases apart. "
                "The output of 'ingest-files' lists the files that failed on the server, with the error ID"
            )
        if 0 < len(self.mediafiles_no_id) <= self.maximum_prints:
            return (
                f"The data XML file contains references to the following multimedia files {explanation}:"
                + list_separator
                + list_separator.join([f"Resource ID: '{x[0]}' | Filepath: '{x[1]}'" for x in self.mediafiles_no_id])
            )
        elif len(self.mediafiles_no_id) > self.maximum_prints:
            return (
                f"The data XML file contains references to multimedia files {explanation}.\n"
                f"    The file with the resource IDs and problematic filenames was saved at "
                f"'{Path(self.csv_directory_path / self.mediafiles_no_id_csv)}'."
            )
        return None

    def _get_mediafiles_failed_msg(self) -> str | None:
        failed_csv = failed_files_csv_path(self.shortcode)
        if 0 < len(self.mediafiles_failed) <= self.maximum_prints:
            return (
                "The data XML file contains references to the following multimedia files "
                f"which failed on the server, according to '{failed_csv}':"
                + list_separator
                + list_separator.join(
                    [
                        f"Resource ID: '{res_id}' | {failed.details.describe(f"Filepath: '{failed.original}'")}"
                        for res_id, failed in self.mediafiles_failed
                    ]
                )
            )
        elif len(self.mediafiles_failed) > self.maximum_prints:
            return (
                f"The data XML file contains references to {len(self.mediafiles_failed)} multimedia files "
                f"which failed on the server. '{failed_csv}' lists them with the error ID and the message."
            )
        return None

    def _get_unused_mediafiles_msg(self) -> str | None:
        if 0 < len(self.unused_mediafiles) <= self.maximum_prints:
            return (
                "The data XML file does not reference the following multimedia files which were previously "
                "uploaded through dsp-ingest:" + list_separator + list_separator.join(self.unused_mediafiles)
            )
        elif len(self.unused_mediafiles) > self.maximum_prints:
            return (
                "The data XML file does not reference all the multimedia files which were previously "
                "uploaded through dsp-ingest.\n"
                f"    The file with the unused filenames was saved at "
                f"'{Path(self.csv_directory_path / self.unused_mediafiles_csv)}'."
            )
        return None

    def _save_csv_if_applicable(self) -> None:
        if (unused_mediafiles_df := self._unused_mediafiles_to_df()) is not None:
            _save_as_csv(unused_mediafiles_df, self.csv_directory_path, self.unused_mediafiles_csv)
        if (no_id_df := self._mediafiles_no_id_to_df()) is not None:
            _save_as_csv(no_id_df, self.csv_directory_path, self.mediafiles_no_id_csv)

    def _unused_mediafiles_to_df(self) -> pd.DataFrame | None:
        return (
            pd.DataFrame({"Multimedia Filenames": self.unused_mediafiles})
            if len(self.unused_mediafiles) > self.maximum_prints
            else None
        )

    def _mediafiles_no_id_to_df(self) -> pd.DataFrame | None:
        return (
            pd.DataFrame(
                {
                    "Resource ID": [x[0] for x in self.mediafiles_no_id],
                    "Filepath": [x[1] for x in self.mediafiles_no_id],
                }
            )
            if len(self.mediafiles_no_id) > self.maximum_prints
            else None
        )


def _save_as_csv(df: pd.DataFrame, directory_path: Path, filename: str) -> None:
    df.to_csv(Path(directory_path, filename), index=False)
