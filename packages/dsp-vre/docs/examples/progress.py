from dsp_vre import vre_permissions
from dsp_vre import vre_results
from dsp_vre import vre_session


def print_progress(event: vre_results.ProgressEvent) -> None:
    """Print the count after each item."""
    if isinstance(event, vre_results.ItemDone):
        print(f"{event.step.name}: {event.done}/{event.total}")


def add_groups(session: vre_session.Session, shortcode: str, groups: list[vre_permissions.Group]) -> None:
    """Add the groups and print the progress."""
    vre_permissions.add_group(session, shortcode=shortcode, groups=groups, on_progress=print_progress)
