import pytest

from dsp_tools.commands.excel2json.models.json_header import DataLegalSettings
from dsp_tools.commands.excel2json.models.json_header import Descriptions
from dsp_tools.commands.excel2json.models.json_header import FilledJsonHeader
from dsp_tools.commands.excel2json.models.json_header import Keywords
from dsp_tools.commands.excel2json.models.json_header import Licenses
from dsp_tools.commands.excel2json.models.json_header import Prefixes
from dsp_tools.commands.excel2json.models.json_header import Project
from dsp_tools.commands.excel2json.models.json_header import User
from dsp_tools.commands.excel2json.models.json_header import Users

SCHEMA = "https://raw.githubusercontent.com/dasch-swiss/dsp-tools/main/packages/dsp-tools/src/dsp_tools/resources/schema/project.json"


@pytest.fixture
def prefixes() -> Prefixes:
    return Prefixes({"dcelements": "http://purl.org/dc/elements/1.1/"})


@pytest.fixture
def descriptions() -> Descriptions:
    return Descriptions({"de": "Beschreibungstext", "en": "description text"})


@pytest.fixture
def keywords() -> Keywords:
    return Keywords(["Keyword 1"])


@pytest.fixture
def licenses() -> Licenses:
    return Licenses(["http://rdfh.ch/licenses/cc-by-4.0"])


@pytest.fixture
def data_legal_settings() -> DataLegalSettings:
    return DataLegalSettings("http://rdfh.ch/licenses/cc-by-4.0", "DaSCH", ["Alice Liddell", "Lewis Carroll"])


@pytest.fixture
def data_legal_settings_empty() -> DataLegalSettings:
    return DataLegalSettings(None, None, [])


@pytest.fixture
def user_member() -> User:
    return User("member", "member@email.ch", "given name2", "family name2", "PW2", "de", isProjectAdmin=False)


@pytest.fixture
def user_admin() -> User:
    return User("admin", "admin@email.ch", "given name3", "family name3", "PW3", "de", isProjectAdmin=True)


@pytest.fixture
def users(user_member: User, user_admin: User) -> Users:
    return Users([user_member, user_admin])


@pytest.fixture
def project_with_users(
    descriptions: Descriptions,
    keywords: Keywords,
    licenses: Licenses,
    data_legal_settings: DataLegalSettings,
    users: Users,
) -> Project:
    return Project(
        "0001",
        "shortname",
        "Longname of the project",
        descriptions,
        keywords,
        licenses,
        data_legal_settings,
        users,
        "public",
    )


@pytest.fixture
def project_no_users(
    descriptions: Descriptions,
    keywords: Keywords,
    licenses: Licenses,
    data_legal_settings_empty: DataLegalSettings,
) -> Project:
    return Project(
        "0001",
        "shortname",
        "Longname of the project",
        descriptions,
        keywords,
        licenses,
        data_legal_settings_empty,
        None,
        "public",
    )


@pytest.fixture
def project_no_licenses(
    descriptions: Descriptions, keywords: Keywords, data_legal_settings_empty: DataLegalSettings
) -> Project:
    return Project(
        "0001",
        "shortname",
        "Longname of the project",
        descriptions,
        keywords,
        Licenses([]),
        data_legal_settings_empty,
        None,
        "public",
    )


@pytest.fixture
def filled_json_header_with_users_without_prefix(project_with_users: Project) -> FilledJsonHeader:
    return FilledJsonHeader(project_with_users, None, {})


@pytest.fixture
def filled_json_header_with_users_with_prefix(project_no_users: Project, prefixes: Prefixes) -> FilledJsonHeader:
    return FilledJsonHeader(project_no_users, prefixes, {})


def test_filled_json_header_with_users_without_prefix(
    filled_json_header_with_users_without_prefix: FilledJsonHeader,
) -> None:
    expected = {
        "$schema": SCHEMA,
        "project": {
            "shortcode": "0001",
            "shortname": "shortname",
            "longname": "Longname of the project",
            "descriptions": {"de": "Beschreibungstext", "en": "description text"},
            "keywords": ["Keyword 1"],
            "enabled_licenses": ["http://rdfh.ch/licenses/cc-by-4.0"],
            "data_license": "http://rdfh.ch/licenses/cc-by-4.0",
            "data_copyright_holder": "DaSCH",
            "default_data_authorship": ["Alice Liddell", "Lewis Carroll"],
            "default_permissions": "public",
            "users": [
                {
                    "username": "member",
                    "email": "member@email.ch",
                    "givenName": "given name2",
                    "familyName": "family name2",
                    "password": "PW2",
                    "lang": "de",
                    "status": True,
                    "projects": [":member"],
                },
                {
                    "username": "admin",
                    "email": "admin@email.ch",
                    "givenName": "given name3",
                    "familyName": "family name3",
                    "password": "PW3",
                    "lang": "de",
                    "status": True,
                    "projects": [":admin", ":member"],
                },
            ],
        },
    }
    res = filled_json_header_with_users_without_prefix.to_dict()
    assert res == expected


def test_filled_json_header_with_users_with_prefix(filled_json_header_with_users_with_prefix: FilledJsonHeader) -> None:
    expected = {
        "prefixes": {"dcelements": "http://purl.org/dc/elements/1.1/"},
        "$schema": SCHEMA,
        "project": {
            "shortcode": "0001",
            "shortname": "shortname",
            "longname": "Longname of the project",
            "descriptions": {"de": "Beschreibungstext", "en": "description text"},
            "keywords": ["Keyword 1"],
            "enabled_licenses": ["http://rdfh.ch/licenses/cc-by-4.0"],
            "default_permissions": "public",
        },
    }
    res = filled_json_header_with_users_with_prefix.to_dict()
    assert res == expected


def test_filled_json_header_no_license(project_no_licenses: Project) -> None:
    header = FilledJsonHeader(project_no_licenses, None, {})
    expected = {
        "$schema": SCHEMA,
        "project": {
            "shortcode": "0001",
            "shortname": "shortname",
            "longname": "Longname of the project",
            "descriptions": {"de": "Beschreibungstext", "en": "description text"},
            "keywords": ["Keyword 1"],
            "enabled_licenses": [],
            "default_permissions": "public",
        },
    }
    res = header.to_dict()
    assert res == expected


class TestDataLegalSettings:
    def test_all_fields(self, data_legal_settings: DataLegalSettings) -> None:
        expected = {
            "data_license": "http://rdfh.ch/licenses/cc-by-4.0",
            "data_copyright_holder": "DaSCH",
            "default_data_authorship": ["Alice Liddell", "Lewis Carroll"],
        }
        assert data_legal_settings.to_dict() == expected

    def test_partial(self) -> None:
        settings = DataLegalSettings(None, "DaSCH", [])
        assert settings.to_dict() == {"data_copyright_holder": "DaSCH"}

    def test_empty(self, data_legal_settings_empty: DataLegalSettings) -> None:
        assert data_legal_settings_empty.to_dict() == {}


if __name__ == "__main__":
    pytest.main([__file__])


def test_project_to_dict_hide_data_on_test_true(project_no_users: Project) -> None:
    project_no_users.hide_data_on_test = True
    assert project_no_users.to_dict()["hide_data_on_test"] is True


def test_project_to_dict_hide_data_on_test_false(project_no_users: Project) -> None:
    assert "hide_data_on_test" not in project_no_users.to_dict()
