from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd
import regex

from dsp_tools.commands.excel2json.exceptions import InvalidFileFormatError
from dsp_tools.commands.excel2json.models.input_error import AtLeastOneValueRequiredProblem
from dsp_tools.commands.excel2json.models.input_error import DuplicatesInColumnProblem
from dsp_tools.commands.excel2json.models.input_error import EmptySheetsProblem
from dsp_tools.commands.excel2json.models.input_error import ExcelFileProblem
from dsp_tools.commands.excel2json.models.input_error import ExcelSheetProblem
from dsp_tools.commands.excel2json.models.input_error import InvalidExcelContentProblem
from dsp_tools.commands.excel2json.models.input_error import MissingValuesProblem
from dsp_tools.commands.excel2json.models.input_error import MoreThanOneRowProblem
from dsp_tools.commands.excel2json.models.input_error import OntologyNamesMismatchProblem
from dsp_tools.commands.excel2json.models.input_error import PositionInExcel
from dsp_tools.commands.excel2json.models.input_error import RequiredColumnMissingProblem
from dsp_tools.commands.excel2json.models.json_header import DataLegalSettings
from dsp_tools.commands.excel2json.models.json_header import Descriptions
from dsp_tools.commands.excel2json.models.json_header import EmptyJsonHeader
from dsp_tools.commands.excel2json.models.json_header import FilledJsonHeader
from dsp_tools.commands.excel2json.models.json_header import JsonHeader
from dsp_tools.commands.excel2json.models.json_header import Keywords
from dsp_tools.commands.excel2json.models.json_header import Licenses
from dsp_tools.commands.excel2json.models.json_header import Prefixes
from dsp_tools.commands.excel2json.models.json_header import Project
from dsp_tools.commands.excel2json.models.json_header import User
from dsp_tools.commands.excel2json.models.json_header import Users
from dsp_tools.commands.excel2json.utils import check_contains_required_columns
from dsp_tools.commands.excel2json.utils import find_missing_required_values
from dsp_tools.commands.excel2json.utils import read_and_clean_all_sheets
from dsp_tools.error.custom_warnings import DspToolsFutureWarning
from dsp_tools.error.problems import Problem
from dsp_tools.utils.data_formats.uri_util import is_uri


def get_json_header(excel_filepath: Path, ontology_names: list[str]) -> JsonHeader:
    """
    Returns the header of the JSON file.
    If the Excel file exists, the header will be filled in.
    Otherwise, it will return a header with the fields left blank.

    Args:
        excel_filepath: path to the excel file
        ontology_names: names of the ontology folders, which the 'ontologies' sheet must list

    Returns:
        JsonHeader object

    Raises:
        InvalidFileFormatError: If the file does not conform to the specifications
    """
    if not excel_filepath.is_file():
        print("No json_header.xlsx file found in the directory, empty header was added.")
        return EmptyJsonHeader()
    sheets_df_dict = read_and_clean_all_sheets(excel_filepath)
    sheets_df_dict = {k.lower(): df for k, df in sheets_df_dict.items()}
    if compliance_problem := _do_all_checks(sheets_df_dict, ontology_names):
        raise InvalidFileFormatError(compliance_problem.execute_error_protocol())
    print("json_header.xlsx file used to construct the json header.")
    return _process_file(sheets_df_dict)


def _do_all_checks(df_dict: dict[str, pd.DataFrame], ontology_names: list[str]) -> ExcelFileProblem | None:
    _futurewarning_about_inexistent_license_info(df_dict)
    if file_problems := _check_if_sheets_are_filled_and_exist(df_dict):
        return file_problems
    sheet_problems = _check_mandatory_sheets(df_dict, ontology_names) + _check_optional_sheets(df_dict)
    if sheet_problems:
        return ExcelFileProblem("json_header.xlsx", sheet_problems)
    return None


def _check_mandatory_sheets(df_dict: dict[str, pd.DataFrame], ontology_names: list[str]) -> list[Problem]:
    problems = [
        _check_prefixes(df_dict["prefixes"]),
        _check_project_sheet(df_dict["project"]),
        _check_descriptions(df_dict["description"]),
        _check_keywords(df_dict["keywords"]),
        _check_ontologies(df_dict["ontologies"], ontology_names),
    ]
    return [x for x in problems if x]


def _check_optional_sheets(df_dict: dict[str, pd.DataFrame]) -> list[Problem]:
    problems: list[ExcelSheetProblem | None] = []
    if (licenses_df := df_dict.get("licenses")) is not None:
        problems.append(_check_licenses(licenses_df))
    if (user_df := df_dict.get("users")) is not None:
        problems.append(_check_all_users(user_df))
    if (legal_df := df_dict.get("data legal settings")) is not None:
        problems.append(_check_data_legal_settings(legal_df))
    return [x for x in problems if x]


def _futurewarning_about_inexistent_license_info(df_dict: dict[str, pd.DataFrame]) -> None:
    if df_dict.get("licenses") is None:
        msg = (
            "The json_header.xlsx file does not have a sheet containing the enabled licenses. "
            "Please note that this will become mandatory in the future."
        )
        warnings.warn(DspToolsFutureWarning(msg))


def _check_if_sheets_are_filled_and_exist(df_dict: dict[str, pd.DataFrame]) -> ExcelFileProblem | None:
    expected_sheets = ["prefixes", "project", "description", "keywords", "ontologies"]

    def _check_df(sheet: str) -> str | None:
        if (df := df_dict.get(sheet)) is None:
            return sheet
        if len(df) == 0:
            return sheet
        return None

    if empty_or_missing_sheets := [x for x in expected_sheets if _check_df(x)]:
        return ExcelFileProblem("json_header.xlsx", [EmptySheetsProblem(empty_or_missing_sheets)])
    return None


def _check_prefixes(df: pd.DataFrame) -> ExcelSheetProblem | None:
    if missing_cols := check_contains_required_columns(df, {"prefixes", "uri"}):
        return ExcelSheetProblem("prefixes", [missing_cols])
    problems: list[Problem] = []
    if missing_vals := find_missing_required_values(df, ["prefixes", "uri"]):
        problems.append(MissingValuesProblem(missing_vals))
    if not (uri_series := pd.Series([is_uri(x) for x in df["uri"].tolist()])).all():
        problematic_uri = df["uri"][~uri_series]
        problematic_vals: list[Problem] = [
            InvalidExcelContentProblem(
                expected_content="A valid URI",
                actual_content=value,
                excel_position=PositionInExcel(column="uri", row=int(str(i)) + 2),
            )
            for i, value in problematic_uri.items()
        ]
        problems.extend(problematic_vals)
    if problems:
        return ExcelSheetProblem("prefixes", problems)
    return None


def _check_project_sheet(df: pd.DataFrame) -> ExcelSheetProblem | None:
    problems: list[Problem] = []
    cols = {"shortcode", "shortname", "longname", "default_permissions"}
    if missing_cols := check_contains_required_columns(df, cols):
        problems.append(missing_cols)
    if len(df) > 1:
        problems.append(MoreThanOneRowProblem(len(df)))
    if problems:
        return ExcelSheetProblem("project", problems)
    if missing_values := find_missing_required_values(df, list(cols)):
        return ExcelSheetProblem("project", [MissingValuesProblem(missing_values)])
    perm_value = str(df.loc[0, "default_permissions"]).strip().lower()
    if perm_value not in ["public", "private"]:
        prob = InvalidExcelContentProblem(
            expected_content="One of: public, private",
            actual_content=perm_value,
            excel_position=PositionInExcel(column="default_permissions", row=2),
        )
        return ExcelSheetProblem("project", [prob])
    if hide_problem := _check_hide_data_on_test(df):
        return ExcelSheetProblem("project", [hide_problem])
    return None


def _check_hide_data_on_test(df: pd.DataFrame) -> InvalidExcelContentProblem | None:
    if "hide_data_on_test" not in df.columns or pd.isna(df.loc[0, "hide_data_on_test"]):
        return None
    value = str(df.loc[0, "hide_data_on_test"]).strip().lower()
    if value in ["true", "false"]:
        return None
    return InvalidExcelContentProblem(
        expected_content="One of: true, false",
        actual_content=value,
        excel_position=PositionInExcel(column="hide_data_on_test", row=2),
    )


def _extract_hide_data_on_test(project_df: pd.DataFrame) -> bool:
    if "hide_data_on_test" not in project_df.columns or pd.isna(project_df.loc[0, "hide_data_on_test"]):
        return False
    return str(project_df.loc[0, "hide_data_on_test"]).strip().lower() == "true"


def _check_descriptions(df: pd.DataFrame) -> ExcelSheetProblem | None:
    if len(df) > 1:
        return ExcelSheetProblem("description", [MoreThanOneRowProblem(len(df))])
    desc_columns = ["description_en", "description_de", "description_fr", "description_it", "description_rm"]
    extracted_desc = _extract_descriptions(df)
    if not extracted_desc.descriptions:
        return ExcelSheetProblem("description", [AtLeastOneValueRequiredProblem(desc_columns, 2)])
    return None


def _check_keywords(df: pd.DataFrame) -> ExcelSheetProblem | None:
    if "keywords" not in df.columns:
        return ExcelSheetProblem("keywords", [RequiredColumnMissingProblem(["keywords"])])
    extracted_keywords = _extract_keywords(df)
    if len(extracted_keywords.keywords) == 0:
        return ExcelSheetProblem("keywords", [MissingValuesProblem([PositionInExcel(column="keywords")])])
    return None


def _check_ontologies(df: pd.DataFrame, ontology_names: list[str]) -> ExcelSheetProblem | None:
    required_cols = ["name", "comment"]
    if missing_cols := check_contains_required_columns(df, set(required_cols)):
        return ExcelSheetProblem("ontologies", [missing_cols])
    problems: list[Problem] = []
    if missing_vals := find_missing_required_values(df, required_cols):
        problems.append(MissingValuesProblem(missing_vals))
    names = df["name"].dropna().astype(str)
    if duplicates := sorted(set(names[names.duplicated()])):
        problems.append(DuplicatesInColumnProblem(column="name", duplicate_values=duplicates))
    if mismatch := _check_ontology_names(set(names), set(ontology_names)):
        problems.append(mismatch)
    if problems:
        return ExcelSheetProblem("ontologies", problems)
    return None


def _check_ontology_names(names_in_sheet: set[str], ontology_names: set[str]) -> OntologyNamesMismatchProblem | None:
    names_without_row = sorted(ontology_names - names_in_sheet)
    names_without_folder = sorted(names_in_sheet - ontology_names)
    if names_without_row or names_without_folder:
        return OntologyNamesMismatchProblem(names_without_row, names_without_folder)
    return None


def _check_licenses(df: pd.DataFrame) -> ExcelSheetProblem | None:
    if missing_cols := check_contains_required_columns(df, {"enabled"}):
        return ExcelSheetProblem("licenses", [missing_cols])
    return None


def _check_data_legal_settings(df: pd.DataFrame) -> ExcelSheetProblem | None:
    required_cols = {"data_license", "data_copyright_holder", "default_data_authorship"}
    if missing_cols := check_contains_required_columns(df, required_cols):
        return ExcelSheetProblem("data legal settings", [missing_cols])
    problems: list[Problem] = []
    for col in ["data_license", "data_copyright_holder"]:
        for i, value in df[col][1:].items():
            if not pd.isna(value):
                problems.append(
                    InvalidExcelContentProblem(
                        expected_content="Only the first row may have a value",
                        actual_content=str(value),
                        excel_position=PositionInExcel(column=col, row=int(str(i)) + 2),
                    )
                )
    if problems:
        return ExcelSheetProblem("data legal settings", problems)
    return None


def _check_all_users(df: pd.DataFrame) -> ExcelSheetProblem | None:
    if not len(df) > 0:
        return None
    required_columns = ["username", "email", "givenname", "password", "familyname", "lang", "role"]
    if missing_cols := check_contains_required_columns(df, set(required_columns)):
        return ExcelSheetProblem("users", [missing_cols])
    required_values = ["username", "email", "givenname", "familyname", "lang", "role"]
    if missing_vals := find_missing_required_values(df, required_values):
        return ExcelSheetProblem("users", [MissingValuesProblem(missing_vals)])
    problems: list[Problem] = []
    for i, row in df.iterrows():
        if user_problem := _check_one_user(row, int(str(i)) + 2):
            problems.extend(user_problem)
    if problems:
        return ExcelSheetProblem("users", problems)
    return None


def _check_one_user(row: pd.Series[str], row_number: int) -> list[InvalidExcelContentProblem]:
    problems: list[InvalidExcelContentProblem] = []
    if bad_language := _check_lang(row["lang"], row_number):
        problems.append(bad_language)
    if bad_email := _check_email(row["email"], row_number):
        problems.append(bad_email)
    if bad_role := _check_role(row["role"], row_number):
        problems.append(bad_role)
    return problems


def _check_lang(value: str, row_num: int) -> InvalidExcelContentProblem | None:
    lang_options = ["en", "de", "fr", "it", "rm"]
    if value.lower() in lang_options:
        return None
    return InvalidExcelContentProblem(
        expected_content="One of: en, de, fr, it, rm",
        actual_content=value,
        excel_position=PositionInExcel(column="lang", row=row_num),
    )


def _check_email(email: str, row_num: int) -> InvalidExcelContentProblem | None:
    if not regex.search(r".+@.+\..+", email):
        return InvalidExcelContentProblem(
            expected_content="A valid email adress",
            actual_content=email,
            excel_position=PositionInExcel(column="email", row=row_num),
        )
    return None


def _check_role(value: str, row_num: int) -> InvalidExcelContentProblem | None:
    possible_roles = ["projectadmin", "projectmember"]
    if value.lower() not in possible_roles:
        return InvalidExcelContentProblem(
            expected_content="One of: projectadmin, projectmember",
            actual_content=value,
            excel_position=PositionInExcel(column="role", row=row_num),
        )
    return None


def _process_file(df_dict: dict[str, pd.DataFrame]) -> FilledJsonHeader:
    prefixes = _extract_prefixes(df_dict["prefixes"])
    project = _extract_project(df_dict)
    ontology_comments = _extract_ontology_comments(df_dict["ontologies"])
    return FilledJsonHeader(project, prefixes, ontology_comments)


def _extract_prefixes(df: pd.DataFrame) -> Prefixes:
    pref: dict[str, str] = dict(zip(df["prefixes"], df["uri"]))
    pref = {k.rstrip(":"): v for k, v in pref.items()}
    return Prefixes(pref)


def _extract_ontology_comments(df: pd.DataFrame) -> dict[str, str]:
    return {str(name): str(comment) for name, comment in zip(df["name"], df["comment"])}


def _extract_project(df_dict: dict[str, pd.DataFrame]) -> Project:
    project_df = df_dict["project"]
    extracted_description = _extract_descriptions(df_dict["description"])
    extracted_keywords = _extract_keywords(df_dict["keywords"])
    if (lic_df := df_dict.get("licenses")) is not None:
        extracted_licenses = _extract_licenses(lic_df)
    else:
        extracted_licenses = Licenses([])
    if (legal_df := df_dict.get("data legal settings")) is not None:
        legal_settings = _extract_data_legal_settings(legal_df)
    else:
        legal_settings = DataLegalSettings(None, None, [])
    all_users = None
    if (user_df := df_dict.get("users")) is not None:
        if len(user_df) > 0:
            all_users = _extract_users(user_df)
    shortcode = str(project_df.loc[0, "shortcode"]).zfill(4)
    default_permissions = str(project_df.loc[0, "default_permissions"]).strip().lower()
    return Project(
        shortcode=shortcode,
        shortname=str(project_df.loc[0, "shortname"]),
        longname=str(project_df.loc[0, "longname"]),
        descriptions=extracted_description,
        keywords=extracted_keywords,
        licenses=extracted_licenses,
        data_legal_settings=legal_settings,
        users=all_users,
        default_permissions=default_permissions,
        hide_data_on_test=_extract_hide_data_on_test(project_df),
    )


def _extract_descriptions(df: pd.DataFrame) -> Descriptions:
    desc_col_dict = _get_description_cols(list(df.columns))
    return Descriptions(
        {lang: str(value) for lang, column in desc_col_dict.items() if not pd.isna(value := df.loc[0, column])}
    )


def _get_description_cols(cols: list[str]) -> dict[str, str]:
    re_pat = r"^(\w*)(en|it|de|fr|rm)$"
    return {found.group(2): x for x in cols if (found := regex.search(re_pat, x))}


def _extract_keywords(df: pd.DataFrame) -> Keywords:
    keywords = list({x for x in df["keywords"] if not pd.isna(x)})
    return Keywords(keywords)


def _extract_licenses(df: pd.DataFrame) -> Licenses:
    licenses = list({x for x in df["enabled"] if not pd.isna(x)})
    return Licenses(licenses)


def _extract_data_legal_settings(df: pd.DataFrame) -> DataLegalSettings:
    if len(df) == 0:
        return DataLegalSettings(None, None, [])
    data_license = None if pd.isna(lic := df.loc[0, "data_license"]) else str(lic)
    copyright_holder = None if pd.isna(holder := df.loc[0, "data_copyright_holder"]) else str(holder)
    authorship = [str(x) for x in df["default_data_authorship"] if not pd.isna(x)]
    return DataLegalSettings(data_license, copyright_holder, authorship)


def _extract_users(df: pd.DataFrame) -> Users:
    users = []
    for _, row in df.iterrows():
        str_row: pd.Series[str] = row
        users.append(_extract_one_user(str_row))
    return Users(users)


def _extract_one_user(row: pd.Series[str]) -> User:
    isProjectAdmin = row["role"].lower() == "projectadmin"
    if pd.isna(pw := row["password"]):
        pw = None  # type: ignore[unreachable]
    return User(
        username=row["username"],
        email=row["email"],
        givenName=row["givenname"],
        familyName=row["familyname"],
        password=pw,
        lang=row["lang"],
        isProjectAdmin=isProjectAdmin,
    )
