import pytest

from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.problem_types import DuplicateName
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.texts import Descriptions
from dsp_vre.models.texts import Language
from dsp_vre.permissions import groups
from dsp_vre.permissions import memberships
from dsp_vre.permissions import users
from dsp_vre.permissions.models.users import Group
from dsp_vre.permissions.models.users import ProjectMembership
from dsp_vre.permissions.models.users import ProjectRole
from dsp_vre.permissions.models.users import User

PARENT = ProjectContext(shortcode="0854")
MEMBERSHIP = MembershipContext(shortcode="0854", username="jdoe")


def _user() -> User:
    return User(username="jdoe", email="jdoe@example.org", given_name="Jane", family_name="Doe", password="secret")


def test_user_factory() -> None:
    result = users.user(
        username="jdoe",
        email="jdoe@example.org",
        given_name="Jane",
        family_name="Doe",
        password="secret",
        language=Language.DE,
    )
    assert result == User(
        username="jdoe",
        email="jdoe@example.org",
        given_name="Jane",
        family_name="Doe",
        password="secret",
        language=Language.DE,
    )


def test_user_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)email expects.*language expects"):
        User(username="jdoe", email=1, given_name="Jane", family_name="Doe", password="secret", language="DE")  # type: ignore[arg-type]


def test_user_as_context() -> None:
    assert _user().as_context() == UserContext(username="jdoe")


def test_valid_user_has_no_problems() -> None:
    assert _user().validate() == ()


def test_invalid_user() -> None:
    user = User(username="j", email="jdoe", given_name=" ", family_name="", password="")
    context = UserContext(username="j")
    expected = (
        ProblemDetails(detail=InvalidFormat(field="username", value="j"), context=context),
        ProblemDetails(detail=InvalidFormat(field="email", value="jdoe"), context=context),
        ProblemDetails(detail=EmptyValue(field="given_name"), context=context),
        ProblemDetails(detail=EmptyValue(field="family_name"), context=context),
        ProblemDetails(detail=EmptyValue(field="password"), context=context),
    )
    assert user.validate() == expected


def test_group_factory() -> None:
    expected = Group(name="editors", descriptions=Descriptions(en="Editors"))
    assert groups.group(name="editors", descriptions=Descriptions(en="Editors")) == expected


def test_group_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)name expects.*descriptions expects"):
        Group(name=1, descriptions="Editors")  # type: ignore[arg-type]


def test_group_as_context() -> None:
    assert Group(name="editors", descriptions=Descriptions(en="Editors")).as_context() == GroupContext(group="editors")


def test_valid_group_has_no_problems() -> None:
    assert Group(name="Senior editors", descriptions=Descriptions(en="Editors")).validate() == ()


def test_invalid_group() -> None:
    context = GroupContext(group="a:b")
    expected = (
        ProblemDetails(detail=InvalidFormat(field="name", value="a:b"), context=context),
        ProblemDetails(detail=MissingLanguage(field="descriptions"), context=context),
    )
    assert Group(name="a:b", descriptions=Descriptions()).validate() == expected


def test_membership_factory_converts_sequences() -> None:
    result = memberships.membership(username="jdoe", role=ProjectRole.ADMIN, groups=["editors"])
    assert result == ProjectMembership(username="jdoe", role=ProjectRole.ADMIN, groups=("editors",))


def test_membership_factory_string_for_groups_raises() -> None:
    with pytest.raises(TypeError, match="groups expects"):
        memberships.membership(username="jdoe", role=ProjectRole.ADMIN, groups="editors")


def test_membership_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)role expects.*groups expects"):
        ProjectMembership(username="jdoe", role="ADMIN", groups=(1,))  # type: ignore[arg-type]


def test_valid_membership_has_no_problems() -> None:
    assert ProjectMembership(username="jdoe", role=ProjectRole.READ, groups=("editors",)).validate(PARENT) == ()


def test_invalid_membership() -> None:
    membership = ProjectMembership(username="jdoe", role=ProjectRole.WRITE, groups=("", "editors", "editors"))
    expected = (
        ProblemDetails(detail=EmptyValue(field="groups"), context=MEMBERSHIP),
        ProblemDetails(detail=DuplicateName(name="editors"), context=MEMBERSHIP),
    )
    assert membership.validate(PARENT) == expected


def test_membership_without_parent_has_no_context() -> None:
    membership = ProjectMembership(username="jdoe", role=ProjectRole.WRITE, groups=(" ",))
    assert membership.validate() == (ProblemDetails(detail=EmptyValue(field="groups")),)


def test_group_descriptions_are_required() -> None:
    with pytest.raises(TypeError, match="descriptions"):
        Group(name="editors")  # type: ignore[call-arg]


def test_group_descriptions_without_text_are_a_problem() -> None:
    assert Group(name="editors", descriptions=Descriptions()).validate() == (
        ProblemDetails(detail=MissingLanguage(field="descriptions"), context=GroupContext(group="editors")),
    )
