from dsp_vre import vre_permissions
from dsp_vre import vre_results
from dsp_vre import vre_session


def print_progress[A: vre_results.Done, P: vre_results.Problem](event: vre_results.Progress[A, P]) -> None:
    """Print the count and the item after each write."""
    print(f"{event.done}/{event.total}: {event.entry.step.to_string()}")


def create_groups(session: vre_session.Session, shortcode: str, groups: list[vre_permissions.Group]) -> None:
    """Create the groups and print the progress."""
    vre_permissions.create_or_skip_groups(session, shortcode, groups, on_progress=print_progress).expect()
