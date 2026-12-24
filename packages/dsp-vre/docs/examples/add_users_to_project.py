from dsp_vre import vre_permissions
from dsp_vre import vre_results
from dsp_vre import vre_session


def add_users_to_project(session: vre_session.Session, shortcode: str, users: list[vre_permissions.User]) -> None:
    """Create each user that is not on the server. Then make all users members of the project."""
    memberships = [
        vre_permissions.membership(
            user=vre_permissions.user_account(username=user.username, email=user.email),
            role=vre_permissions.ProjectRole.WRITE,
        )
        for user in users
    ]
    created = vre_permissions.create_or_ensure_users(session, users).expect_report()
    added = vre_permissions.add_or_skip_memberships(session, shortcode, memberships).expect_report()
    for problem in (*created.failed, *added.failed):
        match problem:
            case vre_results.UserMismatch(email=email):
                print(f"Another person has this username or the email {email}.")
            case _:
                print(problem.to_string())
