from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
import regex

from dsp_tools.commands.excel2json.json_header import _check_all_users
from dsp_tools.commands.excel2json.json_header import _check_data_legal_settings
from dsp_tools.commands.excel2json.json_header import _check_descriptions
from dsp_tools.commands.excel2json.json_header import _check_if_sheets_are_filled_and_exist
from dsp_tools.commands.excel2json.json_header import _check_keywords
from dsp_tools.commands.excel2json.json_header import _check_one_user
from dsp_tools.commands.excel2json.json_header import _check_ontologies
from dsp_tools.commands.excel2json.json_header import _check_prefixes
from dsp_tools.commands.excel2json.json_header import _check_project_sheet
from dsp_tools.commands.excel2json.json_header import _do_all_checks
from dsp_tools.commands.excel2json.json_header import _extract_data_legal_settings
from dsp_tools.commands.excel2json.json_header import _extract_descriptions
from dsp_tools.commands.excel2json.json_header import _extract_keywords
from dsp_tools.commands.excel2json.json_header import _extract_one_user
from dsp_tools.commands.excel2json.json_header import _extract_ontology_comments
from dsp_tools.commands.excel2json.json_header import _extract_prefixes
from dsp_tools.commands.excel2json.json_header import _extract_project
from dsp_tools.commands.excel2json.json_header import _extract_users
from dsp_tools.commands.excel2json.json_header import _process_file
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
from dsp_tools.commands.excel2json.models.json_header import Keywords
from dsp_tools.commands.excel2json.models.json_header import Prefixes
from dsp_tools.commands.excel2json.models.json_header import Project
from dsp_tools.commands.excel2json.models.json_header import User
from dsp_tools.commands.excel2json.models.json_header import Users
from dsp_tools.error.custom_warnings import DspToolsFutureWarning

ONTOLOGY_NAMES = ["onto", "second-onto"]


class TestCheckAll:
    def test_good(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
        licenses_good: pd.DataFrame,
        data_legal_settings_good: pd.DataFrame,
        users_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
            "licenses": licenses_good,
            "data legal settings": data_legal_settings_good,
            "users": users_good,
        }
        assert not _do_all_checks(test_dict, ONTOLOGY_NAMES)

    def test_warns_licenses_missing(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
        users_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
            "users": users_good,
        }
        expected_msg = regex.escape(
            "The json_header.xlsx file does not have a sheet containing the enabled licenses. "
            "Please note that this will become mandatory in the future."
        )
        with pytest.warns(DspToolsFutureWarning, match=expected_msg):
            checks = _do_all_checks(test_dict, ONTOLOGY_NAMES)
        assert not checks

    def test_empty_licenses(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
        users_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
            "licenses": pd.DataFrame({}),
            "users": users_good,
        }
        result = _do_all_checks(test_dict, ONTOLOGY_NAMES)
        assert isinstance(result, ExcelFileProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, ExcelSheetProblem)
        assert problem.sheet_name == "licenses"
        assert len(problem.problems) == 1
        assert isinstance(problem.problems[0], RequiredColumnMissingProblem)
        assert problem.problems[0].columns == ["enabled"]

    def test_empty_sheet_and_missing_sheet(self) -> None:
        test_dict = {
            "prefixes": pd.DataFrame({}),
            "project": pd.DataFrame({"one": [1]}),
            "description": pd.DataFrame({"one": [1]}),
        }
        with pytest.warns(
            DspToolsFutureWarning,
            match=regex.escape("The json_header.xlsx file does not have a sheet containing the enabled licenses"),
        ):
            result = _do_all_checks(test_dict, ONTOLOGY_NAMES)
        assert isinstance(result, ExcelFileProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, EmptySheetsProblem)
        assert set(problem.sheet_names) == {"keywords", "ontologies", "prefixes"}

    def test_user_problems(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
        users_wrong_lang: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
            "users": users_wrong_lang,
        }
        with pytest.warns(
            DspToolsFutureWarning,
            match=regex.escape("The json_header.xlsx file does not have a sheet containing the enabled licenses"),
        ):
            result = _do_all_checks(test_dict, ONTOLOGY_NAMES)
        assert isinstance(result, ExcelFileProblem)
        assert len(result.problems) == 1
        sheet_problem = result.problems[0]
        assert isinstance(sheet_problem, ExcelSheetProblem)
        assert sheet_problem.sheet_name == "users"
        assert len(sheet_problem.problems) == 1
        user_problem = sheet_problem.problems[0]
        assert isinstance(user_problem, InvalidExcelContentProblem)
        assert user_problem.expected_content == "One of: en, de, fr, it, rm"
        assert user_problem.actual_content == "other"
        assert user_problem.excel_position.column == "lang"
        assert user_problem.excel_position.row == 2


class TestCheckIfSheetsExist:
    def test_good_with_users(self) -> None:
        test_dict = {
            "prefixes": pd.DataFrame({"one": [1]}),
            "project": pd.DataFrame({"one": [1]}),
            "description": pd.DataFrame({"one": [1]}),
            "keywords": pd.DataFrame({"one": [1]}),
            "ontologies": pd.DataFrame({"one": [1]}),
            "users": pd.DataFrame({"one": [1]}),
        }
        assert not _check_if_sheets_are_filled_and_exist(test_dict)

    def test_good_no_users(self) -> None:
        test_dict = {
            "prefixes": pd.DataFrame({"one": [1]}),
            "project": pd.DataFrame({"one": [1]}),
            "description": pd.DataFrame({"one": [1]}),
            "keywords": pd.DataFrame({"one": [1]}),
            "ontologies": pd.DataFrame({"one": [1]}),
        }
        assert not _check_if_sheets_are_filled_and_exist(test_dict)

    def test_missing_sheet(self) -> None:
        test_dict = {
            "prefixes": pd.DataFrame({"one": [1]}),
            "project": pd.DataFrame({"one": [1]}),
            "keywords": pd.DataFrame({"one": [1]}),
            "ontologies": pd.DataFrame({"one": [1]}),
            "users": pd.DataFrame({"one": [1]}),
        }
        result = _check_if_sheets_are_filled_and_exist(test_dict)
        assert isinstance(result, ExcelFileProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, EmptySheetsProblem)
        assert problem.sheet_names == ["description"]

    def test_empty_sheet(self) -> None:
        test_dict = {
            "prefixes": pd.DataFrame({"one": [1]}),
            "project": pd.DataFrame({"one": [1]}),
            "description": pd.DataFrame({"one": [1]}),
            "keywords": pd.DataFrame({}),
            "ontologies": pd.DataFrame({"one": [1]}),
        }
        result = _check_if_sheets_are_filled_and_exist(test_dict)
        assert isinstance(result, ExcelFileProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, EmptySheetsProblem)
        assert problem.sheet_names == ["keywords"]


class TestCheckPrefix:
    def test_good(self, prefixes_good: pd.DataFrame) -> None:
        assert not _check_prefixes(prefixes_good)

    def test_missing_value(self, prefixes_missing_val: pd.DataFrame) -> None:
        result = _check_prefixes(prefixes_missing_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "prefixes"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MissingValuesProblem)
        assert len(problem.locations) == 1
        location = problem.locations[0]
        assert location.column == "prefixes"
        assert location.row == 3

    def test_missing_column(self, prefixes_missing_col: pd.DataFrame) -> None:
        result = _check_prefixes(prefixes_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "prefixes"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["prefixes"]

    def test_wrong_value(self, prefixes_wrong_val: pd.DataFrame) -> None:
        result = _check_prefixes(prefixes_wrong_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "prefixes"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "A valid URI"
        assert problem.actual_content == "not a uri"
        assert problem.excel_position.column == "uri"
        assert problem.excel_position.row == 3


class TestCheckOntologies:
    def test_good(self, ontologies_good: pd.DataFrame) -> None:
        assert not _check_ontologies(ontologies_good, ONTOLOGY_NAMES)

    def test_missing_column(self, ontologies_missing_col: pd.DataFrame) -> None:
        result = _check_ontologies(ontologies_missing_col, ONTOLOGY_NAMES)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "ontologies"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["comment"]

    def test_missing_value(self, ontologies_missing_val: pd.DataFrame) -> None:
        result = _check_ontologies(ontologies_missing_val, ONTOLOGY_NAMES)
        assert isinstance(result, ExcelSheetProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MissingValuesProblem)
        assert len(problem.locations) == 1
        location = problem.locations[0]
        assert location.column == "comment"
        assert location.row == 3

    def test_duplicate_name(self, ontologies_duplicate_name: pd.DataFrame) -> None:
        result = _check_ontologies(ontologies_duplicate_name, ["onto"])
        assert isinstance(result, ExcelSheetProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, DuplicatesInColumnProblem)
        assert problem.column == "name"
        assert problem.duplicate_values == ["onto"]

    def test_folder_without_row(self, ontologies_good: pd.DataFrame) -> None:
        result = _check_ontologies(ontologies_good, [*ONTOLOGY_NAMES, "third-onto"])
        assert isinstance(result, ExcelSheetProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, OntologyNamesMismatchProblem)
        assert problem.names_without_row == ["third-onto"]
        assert problem.names_without_folder == []

    def test_row_without_folder(self, ontologies_good: pd.DataFrame) -> None:
        result = _check_ontologies(ontologies_good, ["onto"])
        assert isinstance(result, ExcelSheetProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, OntologyNamesMismatchProblem)
        assert problem.names_without_row == []
        assert problem.names_without_folder == ["second-onto"]


def test_extract_ontology_comments(ontologies_good: pd.DataFrame) -> None:
    result = _extract_ontology_comments(ontologies_good)
    assert result == {"onto": "Onto description", "second-onto": "Second description"}


class TestCheckProject:
    def test_good(self, project_good_no_zero: pd.DataFrame) -> None:
        assert not _check_project_sheet(project_good_no_zero)

    def test_missing_col(self, project_missing_col: pd.DataFrame) -> None:
        result = _check_project_sheet(project_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "project"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["shortcode"]

    def test_more_than_one_row(self, project_too_many_rows: pd.DataFrame) -> None:
        result = _check_project_sheet(project_too_many_rows)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "project"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MoreThanOneRowProblem)
        assert problem.num_rows == 2

    def test_missing_values(self, project_missing_val: pd.DataFrame) -> None:
        result = _check_project_sheet(project_missing_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "project"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MissingValuesProblem)
        assert len(problem.locations) == 1
        location = problem.locations[0]
        assert isinstance(location, PositionInExcel)
        assert location.column == "shortcode"
        assert location.row == 2

    def test_invalid_permissions(self, project_invalid_permissions: pd.DataFrame) -> None:
        result = _check_project_sheet(project_invalid_permissions)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "project"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "One of: public, private"
        assert problem.actual_content == "invalid"
        assert problem.excel_position.column == "default_permissions"
        assert problem.excel_position.row == 2

    @pytest.mark.parametrize("value", [True, False, "true", "FALSE", None])
    def test_hide_data_on_test_valid(self, project_good_no_zero: pd.DataFrame, value: bool | str | None) -> None:
        project_good_no_zero["hide_data_on_test"] = [value]
        assert not _check_project_sheet(project_good_no_zero)

    def test_hide_data_on_test_invalid(self, project_good_no_zero: pd.DataFrame) -> None:
        project_good_no_zero["hide_data_on_test"] = ["yes"]
        result = _check_project_sheet(project_good_no_zero)
        assert isinstance(result, ExcelSheetProblem)
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "One of: true, false"
        assert problem.actual_content == "yes"
        assert problem.excel_position.column == "hide_data_on_test"
        assert problem.excel_position.row == 2


class TestCheckDescription:
    def test_good(self, description_good: pd.DataFrame) -> None:
        assert not _check_descriptions(description_good)

    def test_more_than_one_row(self, description_too_many_rows: pd.DataFrame) -> None:
        result = _check_descriptions(description_too_many_rows)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "description"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MoreThanOneRowProblem)
        assert problem.num_rows == 2

    def test_missing_values(self, description_missing_val: pd.DataFrame) -> None:
        result = _check_descriptions(description_missing_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "description"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, AtLeastOneValueRequiredProblem)
        expected_cols = {"description_en", "description_de", "description_fr", "description_it", "description_rm"}
        assert set(problem.columns) == expected_cols
        assert problem.row_num == 2

    def test_missing_col(self, description_missing_col: pd.DataFrame) -> None:
        result = _check_descriptions(description_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "description"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, AtLeastOneValueRequiredProblem)
        expected_cols = {"description_en", "description_de", "description_fr", "description_it", "description_rm"}
        assert set(problem.columns) == expected_cols
        assert problem.row_num == 2


class TestCheckKeywords:
    def test_good(self, keywords_good: pd.DataFrame) -> None:
        assert not _check_keywords(keywords_good)

    def test_missing_column(self, keywords_missing_col: pd.DataFrame) -> None:
        result = _check_keywords(keywords_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "keywords"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["keywords"]

    def test_missing_value(self, keywords_missing_val: pd.DataFrame) -> None:
        result = _check_keywords(keywords_missing_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "keywords"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MissingValuesProblem)
        assert len(problem.locations) == 1
        location = problem.locations[0]
        assert location.column == "keywords"
        assert not location.row


class TestCheckDataLegalSettings:
    def test_good(self, data_legal_settings_good: pd.DataFrame) -> None:
        assert not _check_data_legal_settings(data_legal_settings_good)

    def test_missing_column(self, data_legal_settings_missing_col: pd.DataFrame) -> None:
        result = _check_data_legal_settings(data_legal_settings_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "data legal settings"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["data_copyright_holder"]

    def test_value_on_second_row(self, data_legal_settings_value_on_second_row: pd.DataFrame) -> None:
        result = _check_data_legal_settings(data_legal_settings_value_on_second_row)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "data legal settings"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "Only the first row may have a value"
        assert problem.actual_content == "http://rdfh.ch/licenses/public-domain"
        assert problem.excel_position.column == "data_license"
        assert problem.excel_position.row == 3


class TestCheckUsers:
    def test_good(self, users_good: pd.DataFrame) -> None:
        assert not _check_all_users(users_good)

    def test_missing_column(self, users_missing_col: pd.DataFrame) -> None:
        result = _check_all_users(users_missing_col)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "users"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, RequiredColumnMissingProblem)
        assert problem.columns == ["password"]

    def test_missing_value(self, users_missing_val: pd.DataFrame) -> None:
        result = _check_all_users(users_missing_val)
        assert isinstance(result, ExcelSheetProblem)
        assert result.sheet_name == "users"
        assert len(result.problems) == 1
        problem = result.problems[0]
        assert isinstance(problem, MissingValuesProblem)
        assert len(problem.locations) == 1
        location = problem.locations[0]
        assert location.column == "username"
        assert location.row == 2


class TestCheckOneUser:
    def test_good(self, user_good: pd.Series[str]) -> None:
        assert not _check_one_user(user_good, 2)

    def test_bad_lang(self, user_wrong_lang: pd.Series[str]) -> None:
        result = _check_one_user(user_wrong_lang, 2)
        assert len(result) == 1
        problem = result[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "One of: en, de, fr, it, rm"
        assert problem.actual_content == "other"
        assert problem.excel_position.column == "lang"
        assert problem.excel_position.row == 2

    def test_bad_email(self, user_wrong_email: pd.Series[str]) -> None:
        result = _check_one_user(user_wrong_email, 2)
        assert len(result) == 1
        problem = result[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "A valid email adress"
        assert problem.actual_content == "not an email"
        assert problem.excel_position.column == "email"
        assert problem.excel_position.row == 2

    def test_bad_role(self, user_wrong_role: pd.Series[str]) -> None:
        result = _check_one_user(user_wrong_role, 2)
        assert len(result) == 1
        problem = result[0]
        assert isinstance(problem, InvalidExcelContentProblem)
        assert problem.expected_content == "One of: projectadmin, projectmember"
        assert problem.actual_content == "other"
        assert problem.excel_position.column == "role"
        assert problem.excel_position.row == 2


class TestProcessFile:
    def test_no_user(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
        }
        result = _process_file(test_dict)
        assert isinstance(result.prefixes, Prefixes)
        assert isinstance(result.project, Project)
        assert result.ontology_comments == {"onto": "Onto description", "second-onto": "Second description"}

    def test_with_user(
        self,
        prefixes_good: pd.DataFrame,
        project_good_missing_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        ontologies_good: pd.DataFrame,
        users_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_missing_zero,
            "description": description_good,
            "keywords": keywords_good,
            "ontologies": ontologies_good,
            "users": users_good,
        }
        result = _process_file(test_dict)
        assert isinstance(result.prefixes, Prefixes)
        assert isinstance(result.project, Project)
        assert result.ontology_comments == {"onto": "Onto description", "second-onto": "Second description"}


def test_extract_prefixes(prefixes_good: pd.DataFrame) -> None:
    result = _extract_prefixes(prefixes_good)
    assert isinstance(result, Prefixes)
    assert result.prefixes == {"foaf": "http://xmlns.com/foaf/0.1/", "sdh": "https://ontome.net/ns/sdhss/"}


class TestExtractProject:
    def test_with_users(
        self,
        project_good_missing_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        users_good: pd.DataFrame,
        licenses_good: pd.DataFrame,
        data_legal_settings_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "project": project_good_missing_zero,
            "description": description_good,
            "keywords": keywords_good,
            "licenses": licenses_good,
            "data legal settings": data_legal_settings_good,
            "users": users_good,
        }
        result = _extract_project(test_dict)
        assert isinstance(result, Project)
        assert result.shortcode == "0011"
        assert result.shortname == "name"
        assert result.longname == "long"
        assert isinstance(result.descriptions, Descriptions)
        assert isinstance(result.keywords, Keywords)
        assert len(result.licenses.licenses) == 2
        assert result.data_legal_settings.data_license == "http://rdfh.ch/licenses/cc-by-4.0"
        assert result.data_legal_settings.data_copyright_holder == "DaSCH"
        assert result.data_legal_settings.default_data_authorship == ["Alice Liddell", "Lewis Carroll"]
        assert isinstance(result.users, Users)

    def test_no_users(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        licenses_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
            "licenses": licenses_good,
        }
        result = _extract_project(test_dict)
        assert result.shortcode == "1111"
        assert result.shortname == "name"
        assert result.longname == "long"
        assert isinstance(result.descriptions, Descriptions)
        assert isinstance(result.keywords, Keywords)
        assert len(result.licenses.licenses) == 2
        assert not result.users

    def test_no_licenses(
        self,
        prefixes_good: pd.DataFrame,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
    ) -> None:
        test_dict = {
            "prefixes": prefixes_good,
            "project": project_good_no_zero,
            "description": description_good,
            "keywords": keywords_good,
        }
        result = _extract_project(test_dict)
        assert result.shortcode == "1111"
        assert result.shortname == "name"
        assert result.longname == "long"
        assert isinstance(result.descriptions, Descriptions)
        assert isinstance(result.keywords, Keywords)
        assert len(result.licenses.licenses) == 0
        assert result.data_legal_settings.data_license is None
        assert result.data_legal_settings.data_copyright_holder is None
        assert result.data_legal_settings.default_data_authorship == []
        assert not result.users

    @pytest.mark.parametrize(("value", "expected"), [(True, True), ("TRUE", True), ("false", False), (None, False)])
    def test_hide_data_on_test(
        self,
        project_good_no_zero: pd.DataFrame,
        description_good: pd.DataFrame,
        keywords_good: pd.DataFrame,
        value: bool | str | None,
        expected: bool,
    ) -> None:
        project_good_no_zero["hide_data_on_test"] = [value]
        test_dict = {"project": project_good_no_zero, "description": description_good, "keywords": keywords_good}
        assert _extract_project(test_dict).hide_data_on_test is expected

    def test_hide_data_on_test_column_absent(
        self, project_good_no_zero: pd.DataFrame, description_good: pd.DataFrame, keywords_good: pd.DataFrame
    ) -> None:
        test_dict = {"project": project_good_no_zero, "description": description_good, "keywords": keywords_good}
        assert _extract_project(test_dict).hide_data_on_test is False


def test_extract_descriptions(description_good: pd.DataFrame) -> None:
    result = _extract_descriptions(description_good)
    assert isinstance(result, Descriptions)
    assert result.descriptions == {"en": "english", "fr": "french"}


def test_extract_keywords(keywords_good: pd.DataFrame) -> None:
    result = _extract_keywords(keywords_good)
    assert isinstance(result, Keywords)
    assert set(result.keywords) == {"one", "three"}


class TestExtractDataLegalSettings:
    def test_good(self, data_legal_settings_good: pd.DataFrame) -> None:
        result = _extract_data_legal_settings(data_legal_settings_good)
        assert isinstance(result, DataLegalSettings)
        assert result.data_license == "http://rdfh.ch/licenses/cc-by-4.0"
        assert result.data_copyright_holder == "DaSCH"
        assert result.default_data_authorship == ["Alice Liddell", "Lewis Carroll"]

    def test_empty_sheet(self) -> None:
        empty = pd.DataFrame({"data_license": [], "data_copyright_holder": [], "default_data_authorship": []})
        result = _extract_data_legal_settings(empty)
        assert result.data_license is None
        assert result.data_copyright_holder is None
        assert result.default_data_authorship == []


class TestUsers:
    def test_extract_users(self, users_good: pd.DataFrame) -> None:
        result = _extract_users(users_good)
        assert isinstance(result, Users)
        assert len(result.users) == 3

    def test_projectadmin(self, users_good: pd.DataFrame) -> None:
        str_row = cast("pd.Series[str]", users_good.loc[1, :])
        result = _extract_one_user(str_row)
        assert isinstance(result, User)
        assert result.username == "Caterpillar"
        assert result.email == "caterpillar@dasch.swiss"
        assert result.givenName == "Caterpillar"
        assert result.familyName == "Wonderland"
        assert result.password is None
        assert result.lang == "de"
        assert result.isProjectAdmin

    def test_projectmember(self, users_good: pd.DataFrame) -> None:
        str_row = cast("pd.Series[str]", users_good.loc[2, :])
        result = _extract_one_user(str_row)
        assert isinstance(result, User)
        assert result.username == "WhiteRabbit"
        assert result.email == "white.rabbit@dasch.swiss"
        assert result.givenName == "White"
        assert result.familyName == "Rabbit"
        assert result.password == "alice8711"
        assert result.lang == "fr"
        assert not result.isProjectAdmin


if __name__ == "__main__":
    pytest.main([__file__])
