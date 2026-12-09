from __future__ import annotations

import pandas as pd
import pytest


@pytest.fixture
def prefixes_good() -> pd.DataFrame:
    return pd.DataFrame(
        {"prefixes": ["foaf:", "sdh"], "uri": ["http://xmlns.com/foaf/0.1/", "https://ontome.net/ns/sdhss/"]}
    )


@pytest.fixture
def prefixes_missing_col() -> pd.DataFrame:
    return pd.DataFrame({"uri": ["http://xmlns.com/foaf/0.1/", "https://ontome.net/ns/sdhss/"]})


@pytest.fixture
def prefixes_missing_val() -> pd.DataFrame:
    return pd.DataFrame(
        {"prefixes": ["foaf:", pd.NA], "uri": ["http://xmlns.com/foaf/0.1/", "https://ontome.net/ns/sdhss/"]}
    )


@pytest.fixture
def prefixes_wrong_val() -> pd.DataFrame:
    return pd.DataFrame({"prefixes": ["foaf:", "sdh"], "uri": ["http://xmlns.com/foaf/0.1/", "not a uri"]})


@pytest.fixture
def licenses_good() -> pd.DataFrame:
    return pd.DataFrame({"enabled": ["http://rdfh.ch/licenses/cc-by-4.0", "http://rdfh.ch/licenses/ai-generated"]})


@pytest.fixture
def data_legal_settings_good() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "data_license": ["http://rdfh.ch/licenses/cc-by-4.0", pd.NA],
            "data_copyright_holder": ["DaSCH", pd.NA],
            "default_data_authorship": ["Alice Liddell", "Lewis Carroll"],
        }
    )


@pytest.fixture
def data_legal_settings_missing_col() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "data_license": ["http://rdfh.ch/licenses/cc-by-4.0"],
            "default_data_authorship": ["Alice Liddell"],
        }
    )


@pytest.fixture
def data_legal_settings_value_on_second_row() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "data_license": ["http://rdfh.ch/licenses/cc-by-4.0", "http://rdfh.ch/licenses/public-domain"],
            "data_copyright_holder": ["DaSCH", pd.NA],
            "default_data_authorship": ["Alice Liddell", "Lewis Carroll"],
        }
    )


@pytest.fixture
def project_good_missing_zero() -> pd.DataFrame:
    return pd.DataFrame(
        {"shortcode": [11], "shortname": ["name"], "longname": ["long"], "default_permissions": ["public"]}
    )


@pytest.fixture
def project_good_no_zero() -> pd.DataFrame:
    return pd.DataFrame(
        {"shortcode": [1111], "shortname": ["name"], "longname": ["long"], "default_permissions": ["public"]}
    )


@pytest.fixture
def project_missing_col() -> pd.DataFrame:
    return pd.DataFrame({"shortname": ["name"], "longname": ["long"], "default_permissions": ["public"]})


@pytest.fixture
def project_missing_val() -> pd.DataFrame:
    return pd.DataFrame(
        {"shortcode": [pd.NA], "shortname": ["name"], "longname": ["long"], "default_permissions": ["public"]}
    )


@pytest.fixture
def project_too_many_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "shortcode": [11, 0],
            "shortname": ["name", pd.NA],
            "longname": ["long", "other"],
            "default_permissions": ["public", "other"],
        }
    )


@pytest.fixture
def project_invalid_permissions() -> pd.DataFrame:
    return pd.DataFrame(
        {"shortcode": [1111], "shortname": ["name"], "longname": ["long"], "default_permissions": ["invalid"]}
    )


@pytest.fixture
def description_good() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "description_en": ["english"],
            "description_de": [pd.NA],
            "fr": ["french"],
            "description_rm": [pd.NA],
        }
    )


@pytest.fixture
def description_too_many_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "description_en": ["english", "en1"],
            "description_de": [pd.NA, pd.NA],
            "fr": ["french", "french2"],
            "description_it": [pd.NA, "it"],
            "description_rm": [pd.NA, pd.NA],
        }
    )


@pytest.fixture
def description_missing_col() -> pd.DataFrame:
    return pd.DataFrame({"other": ["english"]})


@pytest.fixture
def description_missing_val() -> pd.DataFrame:
    return pd.DataFrame({"other": ["english"], "description_en": [pd.NA]})


@pytest.fixture
def keywords_good() -> pd.DataFrame:
    return pd.DataFrame({"keywords": ["one", pd.NA, "three"]})


@pytest.fixture
def keywords_missing_col() -> pd.DataFrame:
    return pd.DataFrame({"other": [1]})


@pytest.fixture
def keywords_missing_val() -> pd.DataFrame:
    return pd.DataFrame({"other": [1], "keywords": [pd.NA]})


@pytest.fixture
def users_good() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "username": ["Alice", "Caterpillar", "WhiteRabbit"],
            "email": ["alice@dasch.swiss", "caterpillar@dasch.swiss", "white.rabbit@dasch.swiss"],
            "givenname": ["Alice Pleasance", "Caterpillar", "White"],
            "familyname": ["Liddell", "Wonderland", "Rabbit"],
            "password": [pd.NA, pd.NA, "alice8711"],
            "lang": ["en", "de", "fr"],
            "role": ["projectadmin", "projectadmin", "projectmember"],
        }
    )


@pytest.fixture
def users_missing_col() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "username": ["Alice"],
            "email": ["alice@dasch.swiss"],
            "givenname": ["Alice Pleasance"],
            "familyname": ["Liddell"],
            "lang": ["fr"],
            "role": ["projectadmin"],
        }
    )


@pytest.fixture
def users_missing_val() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "username": [pd.NA],
            "email": ["alice@dasch.swiss"],
            "givenname": ["Alice Pleasance"],
            "familyname": ["Liddell"],
            "password": ["alice7652"],
            "lang": ["fr"],
            "role": ["projectadmin"],
        }
    )


@pytest.fixture
def users_wrong_lang() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "username": ["Alice"],
            "email": ["alice@dasch.swiss"],
            "givenname": ["Alice Pleasance"],
            "familyname": ["Liddell"],
            "password": ["alice7652"],
            "lang": ["other"],
            "role": ["projectadmin"],
        }
    )


@pytest.fixture
def user_good() -> pd.Series[str]:
    return pd.Series(
        {
            "username": "Alice",
            "email": "alice@dasch.swiss",
            "givenname": "Alice Pleasance",
            "familyname": "Liddell",
            "password": pd.NA,
            "lang": "en",
            "role": "projectadmin",
        }
    )


@pytest.fixture
def user_wrong_lang() -> pd.Series[str]:
    return pd.Series(
        {
            "username": "Alice",
            "email": "alice@dasch.swiss",
            "givenname": "Alice Pleasance",
            "familyname": "Liddell",
            "password": "alice7652",
            "lang": "other",
            "role": "projectadmin",
        }
    )


@pytest.fixture
def user_wrong_email() -> pd.Series[str]:
    return pd.Series(
        {
            "username": "Alice",
            "email": "not an email",
            "givenname": "Alice Pleasance",
            "familyname": "Liddell",
            "password": "alice7652",
            "lang": "fr",
            "role": "projectadmin",
        }
    )


@pytest.fixture
def user_wrong_role() -> pd.Series[str]:
    return pd.Series(
        {
            "username": "Alice",
            "email": "alice@dasch.swiss",
            "givenname": "Alice Pleasance",
            "familyname": "Liddell",
            "password": "alice7652",
            "lang": "fr",
            "role": "other",
        }
    )


@pytest.fixture
def ontologies_good() -> pd.DataFrame:
    return pd.DataFrame({"name": ["onto", "second-onto"], "comment": ["Onto description", "Second description"]})


@pytest.fixture
def ontologies_missing_col() -> pd.DataFrame:
    return pd.DataFrame({"name": ["onto"]})


@pytest.fixture
def ontologies_missing_val() -> pd.DataFrame:
    return pd.DataFrame({"name": ["onto", "second-onto"], "comment": ["Onto description", pd.NA]})


@pytest.fixture
def ontologies_duplicate_name() -> pd.DataFrame:
    return pd.DataFrame({"name": ["onto", "onto"], "comment": ["Onto description", "Other description"]})
