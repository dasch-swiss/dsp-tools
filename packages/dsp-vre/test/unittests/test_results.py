import pytest

from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.results import SkippedItem


def test_skipped_item_needs_a_part() -> None:
    with pytest.raises(TypeError):
        SkippedItem(context=ProjectContext(shortcode="0854"))  # type: ignore[call-arg]
