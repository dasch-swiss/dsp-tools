from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import regex

from dsp_tools.commands.excel2json.exceptions import InvalidFolderStructureError
from dsp_tools.commands.excel2json.json_header import get_json_header
from dsp_tools.commands.excel2json.lists.make_lists import excel2lists
from dsp_tools.commands.excel2json.models.json_header import JsonHeader
from dsp_tools.commands.excel2json.models.json_header import PermissionsOverrulesPrefixed
from dsp_tools.commands.excel2json.old_lists import old_excel2lists
from dsp_tools.commands.excel2json.properties import excel2properties
from dsp_tools.commands.excel2json.resources import excel2resources
from dsp_tools.error.exceptions import UnreachableCodeError
from dsp_tools.error.exceptions import UserDirectoryNotFoundError


def old_excel2json(
    data_model_files: str,
    path_to_output_file: str,
) -> bool:
    """
    Converts a folder containing Excel files into a JSON data model file. The folder must be structured like this:

    ::

        data_model_files
        ├── json_header.xlsx (optional)
        ├── lists
        │   ├── de.xlsx
        │   └── en.xlsx
        └── onto_name (onto_label)
            ├── properties.xlsx
            └── resources.xlsx

    The names of the files must be exactly like in the example. The folder "lists" can be missing, because it is
    optional to have lists in a DSP project. Only XLSX files are allowed.

    Args:
        data_model_files: path to the folder (called "data_model_files" in the example)
        path_to_output_file: path to the file where the output JSON file will be saved

    Raises:
        InvalidFolderStructureError: folder structure is wrong
        UserDirectoryNotFoundError: directory not found

    Returns:
        True if everything went well
    """

    listfolder, onto_folders = _old_validate_folder_structure_and_get_filenames(data_model_files)

    overall_success, project = _old_create_project_json(data_model_files, listfolder, onto_folders)

    with open(path_to_output_file, "w", encoding="utf-8") as f:
        json.dump(project, f, indent=4, ensure_ascii=False)

    print(f"JSON project file successfully saved at {path_to_output_file}")

    return overall_success


def _old_validate_folder_structure_and_get_filenames(data_model_files: str) -> tuple[list[Path], list[Path]]:
    if not Path(data_model_files).is_dir():
        raise UserDirectoryNotFoundError(f"{data_model_files} is not a directory.")
    sub_folders = [x for x in Path(data_model_files).glob("*") if _non_hidden(x) and x.is_dir()]
    files_to_process = []
    onto_folders, onto_files_to_process = _get_and_validate_onto_folder(Path(data_model_files), sub_folders)
    files_to_process.extend(onto_files_to_process)
    listfolder, lists_to_process = _old_get_and_validate_list_folder(data_model_files, sub_folders)
    files_to_process.extend(lists_to_process)
    if len(onto_folders) + len(listfolder) != len(sub_folders):
        raise InvalidFolderStructureError(
            f"The only allowed subfolders in '{data_model_files}' are 'lists' "
            "and folders that match the pattern 'onto_name (onto_label)'"
        )
    if (json_header := Path(data_model_files) / Path("json_header.xlsx")).exists():
        files_to_process.append(str(json_header))
    print("The following files will be processed:")
    print(*(f" - {file}" for file in files_to_process), sep="\n")
    return listfolder, onto_folders


def _old_get_and_validate_list_folder(data_model_files: str, folder: list[Path]) -> tuple[list[Path], list[str]]:
    processed_files: list[str] = []
    listfolder = [x for x in folder if x.is_dir() and x.name == "lists"]
    if listfolder:
        listfolder_contents = [x for x in Path(listfolder[0]).glob("*") if _non_hidden(x)]
        if not all(regex.search(r"(de|en|fr|it|rm).xlsx", file.name) for file in listfolder_contents):
            raise InvalidFolderStructureError(
                f"The only files allowed in '{data_model_files}/lists' are en.xlsx, de.xlsx, fr.xlsx, it.xlsx, rm.xlsx"
            )
        processed_files = [f"{data_model_files}/lists/{file.name}" for file in listfolder_contents]
    return listfolder, processed_files


def excel2json(
    data_model_files: str,
    path_to_output_file: str,
) -> bool:
    """
    Converts a folder containing Excel files into a JSON data model file. The folder must be structured like this:

    ::

        data_model_files
        ├── json_header.xlsx (optional)
        ├── lists
        │   ├── list.xlsx
        │   └── list_1.xlsx
        └── onto_name (onto_label)
            ├── properties.xlsx
            └── resources.xlsx

    The names of the files must be exactly like in the example. The folder "lists" can be missing, because it is
    optional to have lists in a DSP project. Only XLSX files are allowed.

    Args:
        data_model_files: path to the folder (called "data_model_files" in the example)
        path_to_output_file: path to the file where the output JSON file will be saved

    Raises:
        InvalidFolderStructureError: folder structure is wrong
        UserDirectoryNotFoundError: directory not found

    Returns:
        True if everything went well
    """

    listfolder, onto_folders = _validate_folder_structure_and_get_filenames(Path(data_model_files))

    overall_success, project = _create_project_json(data_model_files, onto_folders, listfolder)

    with open(path_to_output_file, "w", encoding="utf-8") as f:
        dump_str = json.dumps(project, indent=4, ensure_ascii=False)
        f.write(dump_str)

    print(f"JSON project file successfully saved at {path_to_output_file}")

    return overall_success


def _validate_folder_structure_and_get_filenames(data_model_files: Path) -> tuple[Path | None, list[Path]]:
    if not data_model_files.is_dir():
        raise UserDirectoryNotFoundError(f"{data_model_files} is not a directory.")
    folder = [x for x in data_model_files.glob("*") if _non_hidden(x)]
    processed_files = []
    onto_folders, processed_onto = _get_and_validate_onto_folder(data_model_files, folder)
    processed_files.extend(processed_onto)
    listfolder, processed_lists = _get_and_validate_list_folder(data_model_files)
    processed_files.extend(processed_lists)
    print("The following files will be processed:")
    print(*(f" - {file}" for file in processed_files), sep="\n")
    return listfolder, onto_folders


def _get_and_validate_onto_folder(data_model_files: Path, folder: list[Path]) -> tuple[list[Path], list[str]]:
    processed_files = []
    onto_folders = [x for x in folder if x.is_dir() and regex.search(r"([\w.-]+) \(([\w.\- ]+)\)", x.name)]
    if not onto_folders:
        raise InvalidFolderStructureError(
            f"'{data_model_files}' must contain at least one subfolder named after the pattern 'onto_name (onto_label)'"
        )
    for onto_folder in onto_folders:
        contents = sorted([x.name for x in Path(onto_folder).glob("*") if _non_hidden(x)])
        if contents != ["properties.xlsx", "resources.xlsx"]:
            raise InvalidFolderStructureError(
                f"'{data_model_files}/{onto_folder.name}' must contain one file 'properties.xlsx' "
                "and one file 'resources.xlsx', but nothing else."
            )
        processed_files.extend([f"{data_model_files}/{onto_folder.name}/{file}" for file in contents])
    return onto_folders, processed_files


def _get_and_validate_list_folder(
    data_model_files: Path,
) -> tuple[Path | None, list[str]]:
    if not (list_dir := (data_model_files / "lists")).is_dir():
        return None, []
    processed_files = [str(file) for file in list_dir.glob("*list*.xlsx") if _non_hidden(file)]
    return list_dir, sorted(processed_files)


def _non_hidden(path: Path) -> bool:
    return not regex.search(r"^(\.|~\$).+", path.name)


def _old_create_project_json(
    data_model_files: str, listfolder: list[Path], onto_folders: list[Path]
) -> tuple[bool, dict[str, Any]]:
    overall_success = True
    lists, success = old_excel2lists(excelfolder=f"{data_model_files}/lists") if listfolder else (None, True)
    if not success:
        overall_success = False
    header = _get_header(data_model_files, onto_folders)
    ontologies, default_permissions_overrule, success = _get_ontologies(
        data_model_files, onto_folders, header.ontology_comments
    )
    if not success:
        overall_success = False
    project = header.to_dict()
    if default_permissions_overrule.non_empty():
        project["project"]["default_permissions_overrule"] = default_permissions_overrule.serialize()
    if lists:
        project["project"]["lists"] = lists
    project["project"]["ontologies"] = ontologies
    project["project"] = _sort_project_dict(project["project"])
    return overall_success, project


def _create_project_json(
    data_model_files: str, onto_folders: list[Path], list_folder: Path | None
) -> tuple[bool, dict[str, Any]]:
    overall_success = True
    lists = None
    if list_folder:
        lists, success = excel2lists(list_folder)
        if not success:
            overall_success = False
    header = _get_header(data_model_files, onto_folders)
    ontologies, default_permissions_overrule, success = _get_ontologies(
        data_model_files, onto_folders, header.ontology_comments
    )
    if not success:
        overall_success = False
    project = header.to_dict()
    if default_permissions_overrule.non_empty():
        project["project"]["default_permissions_overrule"] = default_permissions_overrule.serialize()
    if lists:
        project["project"]["lists"] = lists
    project["project"]["ontologies"] = ontologies
    project["project"] = _sort_project_dict(project["project"])
    return overall_success, project


def _sort_project_dict(unsorted_project_dict: dict[str, Any]) -> dict[str, Any]:
    # order how the keys should appear in the JSON file
    ordered_keys = [
        "shortcode",
        "shortname",
        "longname",
        "descriptions",
        "keywords",
        "enabled_licenses",
        "data_license",
        "data_copyright_holder",
        "default_data_authorship",
        "default_permissions",
        "default_permissions_overrule",
        "hide_data_on_test",
        "users",
        "groups",
        "lists",
        "ontologies",
    ]
    # filter out unused keys, to prevent a KeyError
    ordered_keys = [key for key in ordered_keys if key in unsorted_project_dict]
    # important - if in the future, more keys are added, they must be added to the list above
    if any(forgotten_keys := [key for key in unsorted_project_dict if key not in ordered_keys]):
        raise UnreachableCodeError(
            "The list of keys is outdated. During sorting, the following keys would be discarded: "
            + ", ".join(forgotten_keys)
        )
    # do the actual sorting
    return {key: unsorted_project_dict[key] for key in ordered_keys}


def _get_header(data_model_files: str, onto_folders: list[Path]) -> JsonHeader:
    ontology_names = [_get_ontology_name_and_label(x)[0] for x in onto_folders]
    return get_json_header(Path(data_model_files) / "json_header.xlsx", ontology_names)


def _get_ontology_name_and_label(onto_folder: Path) -> tuple[str, str]:
    name, label = regex.search(r"([\w.-]+) \(([\w.\- ]+)\)", onto_folder.name).groups()  # type: ignore[union-attr]
    return name, label


def _get_ontologies(
    data_model_files: str, onto_folders: list[Path], ontology_comments: dict[str, str]
) -> tuple[list[dict[str, Any]], PermissionsOverrulesPrefixed, bool]:
    success = True
    ontologies = []
    permissions_overrules = PermissionsOverrulesPrefixed(private=[], limited_view=[])
    for onto_folder in onto_folders:
        name, label = _get_ontology_name_and_label(onto_folder)
        resources, r_overrules, success1 = excel2resources(f"{data_model_files}/{onto_folder.name}/resources.xlsx")
        properties, p_overrules, success2 = excel2properties(f"{data_model_files}/{onto_folder.name}/properties.xlsx")
        if not success1 or not success2:
            success = False
        ontologies.append(
            {
                "name": name,
                "label": label,
                "comment": ontology_comments.get(name, ""),
                "properties": properties,
                "resources": resources,
            }
        )
        permissions_overrules.add_overrules(r_overrules, name)
        permissions_overrules.add_overrules(p_overrules, name)
    return ontologies, permissions_overrules, success
