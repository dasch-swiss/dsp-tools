from pathlib import Path


def mapping_csv_path(shortcode: str) -> Path:
    """`ingest-files` writes the mapping of the ingested files here, and `ingest-xmlupload` reads it."""
    return Path(f"mapping-{shortcode}.csv")


def failed_files_csv_path(shortcode: str) -> Path:
    """`ingest-files` writes the files that failed on the server here, and `ingest-xmlupload` reads them."""
    return Path(f"failed-{shortcode}.csv")
