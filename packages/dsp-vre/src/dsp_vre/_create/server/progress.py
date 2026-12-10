"""
The default progress callback of the functions that write to the server.

A function calls `on_item_done` one time for each item of its input, also for an item that exists on the server.
"""


def ignore_progress() -> None:
    """The default `on_item_done`. It does nothing."""
