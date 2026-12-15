from __future__ import annotations

from copy import deepcopy
from typing import cast

import pandas as pd
from loguru import logger
from lxml import etree

from dsp_tools.commands.ingest_xmlupload.create_resources.user_information import IngestInformation
from dsp_tools.commands.ingest_xmlupload.csv_files import failed_files_csv_path
from dsp_tools.commands.ingest_xmlupload.csv_files import mapping_csv_path
from dsp_tools.error.exceptions import UserFilepathNotFoundError
from dsp_vre.clients.ingest_error import FailedIngestFile
from dsp_vre.clients.ingest_error import parse_failed_files_csv


def get_mapping_dict_from_file(shortcode: str) -> dict[str, str]:
    """
    This functions returns the information to replace the original filepaths with the identifier from dsp-ingest.

    Args:
        shortcode: Shortcode of the project

    Returns:
        dictionary with original: identifier from dsp-ingest

    Raises:
        UserFilepathNotFoundError: if no file was found
    """
    filepath = mapping_csv_path(shortcode)
    if not filepath.is_file():
        raise UserFilepathNotFoundError(f"No mapping CSV file was found at {filepath}.")
    df = pd.read_csv(filepath)
    msg = f"The file '{filepath}' is used to map the internal original filepaths to the internal image IDs."
    print(msg)
    logger.info(msg)
    return dict(zip(df["original"].tolist(), df["derivative"].tolist()))


def get_failed_files_from_file(shortcode: str) -> list[FailedIngestFile] | None:
    """
    Reads the files that failed on the server, which `ingest-files` saved in the working directory.

    Args:
        shortcode: Shortcode of the project

    Returns:
        The failed files, or None if the file does not exist or is malformed
    """
    filepath = failed_files_csv_path(shortcode)
    if not filepath.is_file():
        return None
    failed_files = parse_failed_files_csv(filepath.read_text(encoding="utf-8"))
    if failed_files is None:
        logger.warning(f"The file '{filepath}' has an unexpected header or is malformed. It is ignored.")
        return None
    logger.info(f"The file '{filepath}' lists {len(failed_files)} file(s) that failed on the server.")
    return failed_files


def replace_filepath_with_internal_filename(
    xml_tree: etree._Element,
    orig_path_2_asset_id: dict[str, str],
    failed_files: list[FailedIngestFile] | None,
    shortcode: str,
) -> tuple[etree._Element, IngestInformation]:
    """
    Replace the original filepaths in the `<bitstream>` tags by the id filenames of the uploaded files.

    Args:
        xml_tree: The parsed original XML tree
        orig_path_2_asset_id: Mapping from original filenames to asset IDs from the mapping.csv
        failed_files: The files that failed on the server, from the failed-<shortcode>.csv,
            or None if that file does not exist or is malformed
        shortcode: Shortcode of the project

    Returns:
        A copy of the XMl tree, with the replaced filepaths.
        Message informing if all referenced files were uploaded or not.
    """
    no_id_found = []
    failed_on_server = []
    used_media_file_paths = []
    orig_path_2_failed_file = {x.original: x for x in failed_files or []}
    new_tree = deepcopy(xml_tree)
    for elem in new_tree.iter():
        if not _is_bitstream_with_file_path(elem):
            continue
        img_path_str = cast(str, elem.text).strip()
        if img_path_str not in orig_path_2_asset_id and img_path_str.startswith("/"):
            img_path_str = img_path_str[1:]
        res_id = cast("etree._Element", elem.getparent()).attrib["id"]
        if img_path_str in orig_path_2_asset_id:
            elem.text = orig_path_2_asset_id[img_path_str]
            used_media_file_paths.append(img_path_str)
        elif failed_file := orig_path_2_failed_file.get(img_path_str):
            failed_on_server.append((res_id, failed_file))
        else:
            no_id_found.append((res_id, str(elem.text)))

    unused_media_paths = [x for x in orig_path_2_asset_id if x not in used_media_file_paths]
    return new_tree, IngestInformation(
        unused_mediafiles=unused_media_paths,
        mediafiles_no_id=no_id_found,
        mediafiles_failed=failed_on_server,
        shortcode=shortcode,
        failed_files_csv_was_read=failed_files is not None,
    )


def _is_bitstream_with_file_path(elem: etree._Element) -> bool:
    """A placeholder bitstream has a child element and no file path."""
    if not etree.QName(elem).localname.endswith("bitstream") or len(elem) > 0:
        return False
    return bool(elem.text and elem.text.strip())
