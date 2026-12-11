from unittest.mock import Mock

import pytest

from dsp_vre._create import operation
from dsp_vre._create import writes
from dsp_vre._create.models.parsed_project import ParsedList
from dsp_vre._create.models.server_project_info import ListNameToIriLookup
from dsp_vre._create.models.server_project_info import ProjectOnServer
from dsp_vre.controlled_vocabularies.controlled_vocabularies import add_controlled_vocabulary
from dsp_vre.controlled_vocabularies.controlled_vocabularies import controlled_vocabulary
from dsp_vre.controlled_vocabularies.controlled_vocabularies import node
from dsp_vre.controlled_vocabularies.models.controlled_vocabulary import ControlledVocabulary
from dsp_vre.models.complete_input import ExistingItems
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import Success
from dsp_vre.models.session import Session
from dsp_vre.models.texts import Comment
from dsp_vre.models.texts import Label

PROJECT_IRI = "http://rdfh.ch/projects/0854"
SESSION = Session(server="http://0.0.0.0:3333", authentication=Mock())


def _vocabulary(name: str) -> ControlledVocabulary:
    return controlled_vocabulary(
        name=name,
        label=Label(en=name),
        comment=Comment(en=name),
        nodes=[node(name=f"{name}-node", label=Label(en="node"))],
    )


COLORS = _vocabulary("colors")
SHAPES = _vocabulary("shapes")


def _create_lists(parsed: list[ParsedList], *_: object) -> tuple[ListNameToIriLookup, None]:
    lookup = ListNameToIriLookup({x.list_info.name: f"http://rdfh.ch/lists/{x.list_info.name}" for x in parsed})
    return lookup, None


@pytest.fixture
def read_project(monkeypatch: pytest.MonkeyPatch) -> Mock:
    mock = Mock(return_value=ProjectOnServer(project_iri=PROJECT_IRI, existing=ExistingItems()))
    monkeypatch.setattr(operation, "read_project_on_server", mock)
    monkeypatch.setattr(writes, "create_lists", Mock(side_effect=_create_lists))
    return mock


@pytest.mark.usefixtures("read_project")
def test_add_controlled_vocabulary_creates_one_vocabulary() -> None:
    assert add_controlled_vocabulary(SESSION, shortcode="0854", controlled_vocabularies=COLORS) == Success(
        created=(
            CreatedItem(
                context=ControlledVocabularyContext(controlled_vocabulary="colors"), iri="http://rdfh.ch/lists/colors"
            ),
        )
    )


def test_add_controlled_vocabulary_skips_a_vocabulary_that_exists(read_project: Mock) -> None:
    existing = ExistingItems(controlled_vocabularies=frozenset({"colors"}), node_names=frozenset({"colors-node"}))
    read_project.return_value = ProjectOnServer(project_iri=PROJECT_IRI, existing=existing)
    result = add_controlled_vocabulary(SESSION, shortcode="0854", controlled_vocabularies=[COLORS, SHAPES])
    assert result == Success(
        created=(
            CreatedItem(
                context=ControlledVocabularyContext(controlled_vocabulary="shapes"), iri="http://rdfh.ch/lists/shapes"
            ),
        ),
        skipped=(SkippedItem(context=ControlledVocabularyContext(controlled_vocabulary="colors")),),
    )


@pytest.mark.usefixtures("read_project")
def test_add_controlled_vocabulary_with_invalid_input_writes_nothing() -> None:
    result = add_controlled_vocabulary(SESSION, shortcode="0854", controlled_vocabularies=[COLORS, COLORS])
    assert isinstance(result, Failure)
    writes.create_lists.assert_not_called()  # type: ignore[attr-defined]
