import pytest

from dsp_tools.commands.create.models.create_problems import CollectedProblems
from dsp_tools.commands.create.models.create_problems import InputProblem
from dsp_tools.commands.create.models.create_problems import InputProblemType
from dsp_tools.commands.create.models.parsed_project import DefaultPermissions
from dsp_tools.commands.create.models.parsed_project import GlobalLimitedViewPermission
from dsp_tools.commands.create.models.parsed_project import LimitedViewPermissionsSelection
from dsp_tools.commands.create.models.parsed_project import ParsedPermissions
from dsp_tools.commands.create.models.parsed_project import ParsedProject
from dsp_tools.commands.create.models.parsed_project import ParsedProjectMetadata
from dsp_tools.commands.create.models.parsed_project import ParsedUser
from dsp_tools.commands.create.models.parsed_project import ParsedUserMemberShipInfo
from dsp_tools.commands.create.parsing.parse_project import _parse_all_ontologies
from dsp_tools.commands.create.parsing.parse_project import _parse_groups
from dsp_tools.commands.create.parsing.parse_project import _parse_one_group
from dsp_tools.commands.create.parsing.parse_project import _parse_one_user
from dsp_tools.commands.create.parsing.parse_project import _parse_permissions
from dsp_tools.commands.create.parsing.parse_project import _parse_users
from dsp_tools.commands.create.parsing.parse_project import parse_lists
from dsp_tools.commands.create.parsing.parse_project import parse_metadata
from dsp_tools.commands.create.parsing.parse_project import parse_project
from test.unittests.commands.create.constants import ONTO_NAMESPACE_STR


class TestParseProject:
    def test_parse_project_success(self, project_json_systematic):
        result = parse_project(project_json_systematic, "http://localhost:3333")
        assert isinstance(result, ParsedProject)
        assert isinstance(result.prefixes, dict)
        assert isinstance(result.project_metadata, ParsedProjectMetadata)
        assert isinstance(result.permissions, ParsedPermissions)
        assert isinstance(result.groups, list)
        assert isinstance(result.users, list)
        assert isinstance(result.lists, list)
        assert isinstance(result.ontologies, list)
        assert result.project_metadata.shortcode == "4123"
        assert result.project_metadata.shortname == "systematic-tp"
        assert len(result.ontologies) == 2
        assert len(result.lists) == 2
        assert len(result.groups) == 2
        assert len(result.users) == 6

    def test_parse_project_failure(self, minimal_failing_project):
        result = parse_project(minimal_failing_project, "http://localhost:3333")
        assert isinstance(result, list)
        assert len(result) == 1


class TestParseMetadata:
    def test_parse_metadata_complete(self, project_json_systematic):
        result = parse_metadata(project_json_systematic["project"])
        assert isinstance(result, ParsedProjectMetadata)
        assert result.shortcode == "4123"
        assert result.shortname == "systematic-tp"
        assert result.longname == "systematic test project"
        expected_descriptions = {
            "en": "A systematic test project",
            "de": "Ein systematisches Testprojekt",
            "rm": "Rumantsch descripziun",
        }
        assert result.descriptions == expected_descriptions
        assert result.keywords == ["test", "testing"]
        assert len(result.enabled_licenses) == 3


class TestParsePermissions:
    def test_parse_permissions_without_overrule(self, prefixes):
        proj = {"default_permissions": "private"}
        perm, problems = _parse_permissions(proj, prefixes)
        assert problems is None
        assert isinstance(perm, ParsedPermissions)
        assert perm.default_permissions == DefaultPermissions.PRIVATE
        assert perm.overrule_private is None
        assert perm.overrule_limited_view == GlobalLimitedViewPermission.NONE

    def test_parse_permissions_hide_data_on_test_absent(self, prefixes):
        perm, _ = _parse_permissions({"default_permissions": "public"}, prefixes)
        assert isinstance(perm, ParsedPermissions)
        assert perm.hide_data_on_test is False

    def test_parse_permissions_hide_data_on_test_true(self, prefixes):
        proj = {"default_permissions": "public", "hide_data_on_test": True}
        perm, problems = _parse_permissions(proj, prefixes)
        assert problems is None
        assert isinstance(perm, ParsedPermissions)
        assert perm.default_permissions == DefaultPermissions.PUBLIC
        assert perm.hide_data_on_test is True

    def test_parse_permissions_limited_view_all(self, prefixes):
        proj = {
            "default_permissions": "public",
            "default_permissions_overrule": {"limited_view": "all"},
        }
        perm, problems = _parse_permissions(proj, prefixes)
        assert problems is None
        assert isinstance(perm, ParsedPermissions)
        assert perm.default_permissions == DefaultPermissions.PUBLIC
        assert perm.overrule_private is None
        assert perm.overrule_limited_view == GlobalLimitedViewPermission.ALL

    def test_parse_permissions_with_overrule_some(self, prefixes):
        proj = {
            "default_permissions": "public",
            "default_permissions_overrule": {"private": ["onto:privateProp"], "limited_view": ["onto:Image"]},
        }
        perm, problems = _parse_permissions(proj, prefixes)
        assert problems is None
        assert isinstance(perm, ParsedPermissions)
        assert perm.default_permissions == DefaultPermissions.PUBLIC
        assert perm.overrule_private == [f"{ONTO_NAMESPACE_STR}privateProp"]
        assert isinstance(perm.overrule_limited_view, LimitedViewPermissionsSelection)
        assert perm.overrule_limited_view.limited_selection == [f"{ONTO_NAMESPACE_STR}Image"]

    def test_parse_permissions_unresolvable_prefix(self, prefixes):
        proj = {
            "default_permissions": "public",
            "default_permissions_overrule": {"private": ["inexistent:privateProp"]},
        }
        perm, problems = _parse_permissions(proj, prefixes)
        assert perm is None
        assert isinstance(problems, CollectedProblems)
        assert len(problems.problems) == 1
        assert problems.problems[0].problematic_object == "inexistent:privateProp"
        assert problems.problems[0].problem == InputProblemType.PREFIX_COULD_NOT_BE_RESOLVED


class TestParseGroups:
    def test_parse_groups_empty(self, project_json_create):
        result = _parse_groups(project_json_create["project"])
        assert len(result) == 1

    def test_parse_groups_with_groups(self, project_json_systematic):
        result = _parse_groups(project_json_systematic["project"])
        assert len(result) == 2

    def test_parse_groups_missing_key(self, minimal_project_json):
        result = _parse_groups(minimal_project_json)
        assert len(result) == 0

    def test_parse_one_group(self, project_json_create):
        result = _parse_one_group(project_json_create["project"]["groups"][0])
        assert result.name == "testGroup"
        assert len(result.descriptions) == 2
        en_desc = next(x for x in result.descriptions if x.lang == "en")
        assert en_desc.text == "Test group"
        de_desc = next(x for x in result.descriptions if x.lang == "de")
        assert de_desc.text == "Testgruppe"


class TestParseUsers:
    def test_parse_users_empty(self, project_json_create):
        users, memberships, problems = _parse_users(project_json_create["project"])
        assert len(users) == 3
        assert len(memberships) == 3
        assert not problems

    def test_parse_users_with_users(self, project_json_systematic):
        users, memberships, problems = _parse_users(project_json_systematic["project"])
        assert len(users) == 6
        assert len(memberships) == 6
        assert not problems

    def test_parse_users_missing_key(self, minimal_project_json):
        users, memberships, problems = _parse_users(minimal_project_json)
        assert len(users) == 0
        assert len(memberships) == 0
        assert not problems

    @pytest.mark.parametrize(
        ("projects", "expected_is_admin"),
        [
            (["minimal:admin"], True),
            (["minimal:member"], False),
            (["other-project:admin"], False),
        ],
    )
    def test_parse_users_is_admin(self, minimal_project_json, projects, expected_is_admin):
        minimal_project_json["users"] = [
            {
                "username": "test_user",
                "email": "test@example.com",
                "givenName": "Test",
                "familyName": "User",
                "password": "pw",
                "projects": projects,
            }
        ]
        _, memberships, problems = _parse_users(minimal_project_json)
        assert not problems
        assert len(memberships) == 1
        assert memberships[0].is_admin == expected_is_admin

    def test_only_mandatory(self, project_json_create):
        user = project_json_create["project"]["users"][0]
        result = _parse_one_user(user, "create")
        assert isinstance(result, tuple)
        parsed_u, parsed_mem = result
        assert parsed_u.username == "user_only_mandatory"
        assert parsed_u.email == "user-1@test.org"
        assert parsed_u.given_name == "user"
        assert parsed_u.family_name == "one"
        assert parsed_u.password == "111"
        assert parsed_u.lang == "en"
        assert parsed_mem.username == "user_only_mandatory"
        assert not parsed_mem.is_admin
        assert not parsed_mem.groups

    def test_admin(self, project_json_create):
        user = project_json_create["project"]["users"][1]
        result = _parse_one_user(user, "create")
        assert isinstance(result, tuple)
        parsed_u, parsed_mem = result
        assert parsed_u.username == "User_admin"
        assert parsed_u.email == "user-2@test.org"
        assert parsed_u.given_name == "user"
        assert parsed_u.family_name == "two"
        assert parsed_u.password == "222"
        assert parsed_u.lang == "de"
        assert parsed_mem.username == "User_admin"
        assert parsed_mem.is_admin
        assert not parsed_mem.groups

    def test_with_group(self, project_json_create):
        user = project_json_create["project"]["users"][2]
        result = _parse_one_user(user, "create")
        assert isinstance(result, tuple)
        parsed_u, parsed_mem = result
        assert parsed_u.username == "User_member_and_group"
        assert parsed_u.email == "user-3@test.org"
        assert parsed_u.given_name == "user"
        assert parsed_u.family_name == "three"
        assert parsed_u.password == "333"
        assert parsed_u.lang == "fr"
        assert parsed_mem.username == "User_member_and_group"
        assert not parsed_mem.is_admin
        assert parsed_mem.groups == ["testGroup"]

    def test_password_from_user_dict(self, monkeypatch):
        monkeypatch.setenv("DSP_USER_PASSWORD", "env_password")
        user_dict = {
            "username": "test_user",
            "email": "test@example.com",
            "givenName": "Test",
            "familyName": "User",
            "password": "dict_password",
        }
        result = _parse_one_user(user_dict, "test-project")
        assert isinstance(result, tuple)
        parsed_u, parsed_mem = result
        assert isinstance(parsed_u, ParsedUser)
        assert isinstance(parsed_mem, ParsedUserMemberShipInfo)
        assert parsed_u.password == "dict_password"
        assert parsed_u.username == "test_user"
        assert parsed_u.email == "test@example.com"
        assert parsed_u.given_name == "Test"
        assert parsed_u.family_name == "User"
        assert parsed_u.lang == "en"

    def test_password_from_env_var(self, monkeypatch):
        monkeypatch.setenv("DSP_USER_PASSWORD", "env_password")
        user_dict = {
            "username": "test_user",
            "email": "test@example.com",
            "givenName": "Test",
            "familyName": "User",
            "password": "",
        }
        result = _parse_one_user(user_dict, "test-project")
        assert isinstance(result, tuple)
        parsed_u, parsed_mem = result
        assert isinstance(parsed_u, ParsedUser)
        assert isinstance(parsed_mem, ParsedUserMemberShipInfo)
        assert parsed_u.password == "env_password"
        assert parsed_u.username == "test_user"

    def test_no_password_no_env_var(self, monkeypatch):
        monkeypatch.delenv("DSP_USER_PASSWORD", raising=False)
        user_dict = {
            "username": "test_user",
            "email": "test@example.com",
            "givenName": "Test",
            "familyName": "User",
            "password": "",
        }
        result = _parse_one_user(user_dict, "test-project")
        assert isinstance(result, InputProblem)
        assert result.problematic_object == "test_user"
        assert result.problem == InputProblemType.USER_PASSWORD_NOT_SET


class TestParseLists:
    def test_parse_lists_with_lists(self, project_json_create):
        result = parse_lists(project_json_create["project"])
        assert len(result) == 2


class TestParseAllOntologies:
    def test_parse_all_ontologies_create_project(self, project_json_create, prefixes):
        ontos, failures = _parse_all_ontologies(project_json_create["project"], prefixes)
        assert len(ontos) == 3
        assert len(failures) == 0

    def test_parse_all_ontologies_systematic(self, minimal_failing_project, prefixes):
        ontos, failures = _parse_all_ontologies(minimal_failing_project["project"], prefixes)
        assert len(ontos) == 0
        assert len(failures) == 1
        onto_fail = failures.pop(0)
        assert onto_fail.header == "During the parsing of the ontology 'onto' the following errors occurred"
        assert len(onto_fail.problems) == 1
