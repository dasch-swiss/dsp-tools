# ingest-files — Quick Reference

Implements `dsp-tools ingest-files`: kick off the bulk ingest on the server and wait until it has finished.
It is step 2 of the split xmlupload workflow (`upload-files` → `ingest-files` → `ingest-xmlupload`).

After the mapping, `ingest_files` saves and reports the `failed.csv` of the server as `failed-<shortcode>.csv`.
A missing or malformed list never fails the command.
A refusal (401 or 403) raises `BadCredentialsError`, as for the mapping.
