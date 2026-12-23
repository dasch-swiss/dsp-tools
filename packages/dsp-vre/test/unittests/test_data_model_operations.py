"""The operation that writes a data model, and the one that only validates it."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from typing import TYPE_CHECKING
from typing import Any
from typing import ClassVar
from typing import Never
from typing import assert_type
from unittest.mock import Mock

import pytest
from rdflib import Literal

from dsp_vre import vre_data_model
from dsp_vre._constants import KNORA_API_NAME
from dsp_vre._controlled_vocabularies.models.handles import ControlledVocabularyHandle
from dsp_vre._data_model import operations
from dsp_vre._data_model.models.on_server import DataModelsOnServer
from dsp_vre._data_model.models.on_server import DataModelVersion
from dsp_vre._data_model.models.on_server import InDataModel
from dsp_vre._data_model.models.visibility import VisibilityTarget
from dsp_vre._data_model.primitives import cardinalities as cardinality_primitives
from dsp_vre._data_model.primitives import classes as class_primitives
from dsp_vre._data_model.primitives import data_models as data_model_primitives
from dsp_vre._data_model.primitives import properties as property_primitives
from dsp_vre._data_model.primitives import visibilities as visibility_primitives
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._permissions.grants import GRANTS
from dsp_vre._project.models.handle import ProjectHandle
from dsp_vre.vre_data_model import DataModelPreview
from dsp_vre.vre_data_model import DataModelProblem
from dsp_vre.vre_data_model import create_or_skip_data_model
from dsp_vre.vre_data_model import names
from dsp_vre.vre_data_model import validate_data_model
from dsp_vre.vre_permissions import FileVisibility
from dsp_vre.vre_permissions import Visibility
from dsp_vre.vre_results import AlreadyExists
from dsp_vre.vre_results import CardinalityContext
from dsp_vre.vre_results import CircularInheritance
from dsp_vre.vre_results import Conflict
from dsp_vre.vre_results import ConnectionLostError
from dsp_vre.vre_results import Created
from dsp_vre.vre_results import DataModelContext
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import Entry
from dsp_vre.vre_results import Existing
from dsp_vre.vre_results import Failure
from dsp_vre.vre_results import FileVisibilityContext
from dsp_vre.vre_results import InvalidInput
from dsp_vre.vre_results import MalformedAnswerError
from dsp_vre.vre_results import MissingRight
from dsp_vre.vre_results import MissingRightError
from dsp_vre.vre_results import NotAttempted
from dsp_vre.vre_results import NotFound
from dsp_vre.vre_results import NotSupportedYet
from dsp_vre.vre_results import OutcomeUnknown
from dsp_vre.vre_results import PermissionSettingsContext
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import Rejected
from dsp_vre.vre_results import Report
from dsp_vre.vre_results import RequiredRole
from dsp_vre.vre_results import Stopped
from dsp_vre.vre_results import Success
from dsp_vre.vre_results import UnresolvedReference
from dsp_vre.vre_results import VisibilityContext
from dsp_vre.vre_results import VisibilityMismatch
from dsp_vre.vre_results import VisibilityMismatchError
from dsp_vre.vre_results import Written
from dsp_vre.vre_session import Session
from dsp_vre.vre_texts import label

if TYPE_CHECKING:
    from dsp_vre.vre_data_model import ClassName
    from dsp_vre.vre_data_model import PropertyName
    from dsp_vre.vre_results import Context
    from dsp_vre.vre_results import Progress
    from dsp_vre.vre_results import Result

SHORTCODE = "0854"
SESSION = Session(server="http://localhost:3333", authentication=Mock())
PROJECT = ProjectContext(shortcode=SHORTCODE)
HANDLE = ProjectHandle(server=SESSION.server, shortcode=SHORTCODE, iri="project-iri")
DEFECT = ConnectionLostError("down")
LABEL = label(en="Label")

BIBLIO, ATLAS = names("biblio"), names("atlas")
BIBLIO_IRI = "http://localhost:3333/ontology/0854/biblio/v2"
BIBLIO_CONTEXT = DataModelContext(data_model="biblio")
BIBLIO_MODEL = vre_data_model.data_model(BIBLIO, label="Bibliography")
BOOK, PAGE, NOVEL = BIBLIO.cls("Book"), BIBLIO.cls("Page"), BIBLIO.cls("Novel")
TITLE, NOTE = BIBLIO.prop("title"), BIBLIO.prop("note")


def _text(name: PropertyName, **kwargs: Any) -> vre_data_model.TextOneLineProperty:
    return vre_data_model.text_one_line_property(name, label=LABEL, **kwargs)


def _plain(name: ClassName, *properties: PropertyName, **kwargs: Any) -> vre_data_model.PlainClass:
    cardinalities = [vre_data_model.one_cardinality(x) for x in properties]
    return vre_data_model.plain_class(name, label=LABEL, cardinalities=cardinalities, **kwargs)


def _image(name: ClassName, *properties: PropertyName, **kwargs: Any) -> vre_data_model.ImageClass:
    cardinalities = [vre_data_model.one_cardinality(x) for x in properties]
    return vre_data_model.image_class(name, label=LABEL, cardinalities=cardinalities, **kwargs)


def _version(number: int, data_model: str = "biblio") -> DataModelVersion:
    return DataModelVersion(
        server=SESSION.server, shortcode=SHORTCODE, data_model=data_model, last_modification_date=Literal(number)
    )


def _card(class_name: ClassName, property_name: PropertyName) -> CardinalityContext:
    return CardinalityContext(class_name=class_name, property_name=property_name)


def _vis(item: ClassName | PropertyName) -> VisibilityContext:
    return VisibilityContext(item=item)


def _created(name: ClassName | PropertyName) -> Success[Created]:
    return Success(Created(context=name, iri=f"{BIBLIO_IRI}#{name.name}"))


def _existing(name: ClassName | PropertyName) -> Success[Existing]:
    return Success(Existing(context=name, iri=f"{BIBLIO_IRI}#{name.name}"))


def _written(context: Context) -> Success[Written]:
    return Success(Written(context=context))


def _blocked(context: Context, by: Context | None) -> Failure[NotAttempted]:
    return Failure(NotAttempted(context=context, blocked_by=by))


CREATED_BIBLIO = Success(Created(context=BIBLIO_CONTEXT, iri=BIBLIO_IRI))
EXISTING_BIBLIO = Success(Existing(context=BIBLIO_CONTEXT, iri=BIBLIO_IRI))


def _item(context: Any) -> Context:
    match context:
        case VisibilityContext():
            return context.item
        case CardinalityContext() | FileVisibilityContext():
            return context.class_name
        case _:
            item: Context = context
            return item


def _report(*outcomes: Result[Any, Any]) -> Report[Any, Any]:
    contexts = [x.problem.context if isinstance(x, Failure) else x.value.context for x in outcomes]
    return Report(tuple(Entry(step=x, item=_item(x), outcome=y) for x, y in zip(contexts, outcomes, strict=True)))


class Server:
    """
    Replaces the primitives. Each write succeeds and changes the version of its data model, except for the contexts
    in `outcomes`. `calls` holds the context and the options of each write.
    """

    def __init__(self) -> None:
        self.outcomes: dict[Context, Failure[Any] | Exception] = {}
        self.calls: list[tuple[Context, dict[str, Any]]] = []
        self.visibilities: Result[dict[VisibilityTarget, frozenset[tuple[str, str]]], Any] = Success({})
        self.vocabularies: dict[str, ControlledVocabularyHandle] = {}
        self.read_vocabularies = Mock(side_effect=lambda *_: Success(self.vocabularies))
        self.read_data_models = Mock()
        self._versions: defaultdict[str, int] = defaultdict(int)
        self.has()

    def has(
        self,
        *,
        data_models: tuple[str, ...] = (),
        classes: dict[ClassName, dict[PropertyName, int]] | None = None,
        properties: tuple[PropertyName, ...] = (),
    ) -> None:
        positions = classes or {}
        self.read_data_models.return_value = Success(
            DataModelsOnServer(
                project=HANDLE,
                items=ExistingItems(
                    data_models=frozenset(data_models),
                    plain_classes=frozenset(positions),
                    properties=frozenset(properties),
                ),
                versions={x: _version(0, x) for x in data_models},
                positions=positions,
            )
        )

    def create_data_model(self, _s: Session, _c: str, item: Any, **options: Any) -> Any:
        done = Created(context=item.as_context(), iri=BIBLIO_IRI)
        return self._write(item.name, done, options)

    def create_item(self, _s: Session, _c: str, definition: Any, **options: Any) -> Any:
        return self._write(definition.data_model, _created(definition.name).value, options)

    def add_cardinality(self, _s: Session, _c: str, definition: Any, **options: Any) -> Any:
        return self._write(definition.data_model, Written(context=definition.as_context()), options)

    def add_visibility(self, _s: Session, _c: str, definition: Any, **options: Any) -> Any:
        self.calls.append((definition.as_context(), options))
        return self._outcome(definition.as_context()) or _written(definition.as_context())

    def _write(self, data_model: str, done: Created | Written, options: dict[str, Any]) -> Any:
        self.calls.append((done.context, options))
        if failure := self._outcome(done.context):
            return failure
        self._versions[data_model] += 1
        return Success(InDataModel(done=done, version=_version(self._versions[data_model], data_model)))

    def _outcome(self, context: Context) -> Failure[Any] | None:
        outcome = self.outcomes.get(context)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    @property
    def written(self) -> list[Context]:
        return [context for context, _ in self.calls]

    def options(self, name: str) -> list[Any]:
        return [options.get(name) for _, options in self.calls]


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    """The project exists and is empty."""
    fake = Server()
    monkeypatch.setattr(operations, "read_controlled_vocabularies", fake.read_vocabularies)
    monkeypatch.setattr(data_model_primitives, "read_data_models", fake.read_data_models)
    monkeypatch.setattr(data_model_primitives, "create_data_model", fake.create_data_model)
    monkeypatch.setattr(class_primitives, "create_class", fake.create_item)
    monkeypatch.setattr(property_primitives, "create_property", fake.create_item)
    monkeypatch.setattr(cardinality_primitives, "add_cardinality", fake.add_cardinality)
    monkeypatch.setattr(visibility_primitives, "add_visibility", fake.add_visibility)
    monkeypatch.setattr(visibility_primitives, "read_visibilities", lambda *_, **__: fake.visibilities)
    return fake


class TestNewItems:
    @pytest.mark.usefixtures("server")
    def test_each_item_follows_the_items_that_it_needs(self) -> None:
        link = vre_data_model.link_property(BIBLIO.prop("link"), label=LABEL, target_restriction=BOOK)
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            properties=[
                _text(BIBLIO.prop("subtitle"), project_super_properties=[TITLE], subject_class=NOVEL),
                _text(TITLE),
                link,
            ],
            classes=[
                _plain(NOVEL, BIBLIO.prop("subtitle"), link.name, project_super_classes=[BOOK]),
                _plain(BOOK, TITLE),
            ],
        )
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(BOOK),
                _created(NOVEL),
                _created(link.name),
                _written(_card(NOVEL, link.name)),
                _created(TITLE),
                _created(BIBLIO.prop("subtitle")),
                _written(_card(NOVEL, BIBLIO.prop("subtitle"))),
                _written(_card(BOOK, TITLE)),
            )
        )

    def test_two_classes_that_link_to_each_other(self, server: Server) -> None:
        links = [
            vre_data_model.link_property(
                BIBLIO.prop(name), label=LABEL, subject_class=subject, target_restriction=target
            )
            for name, subject, target in [("to", BOOK, NOVEL), ("from", NOVEL, BOOK)]
        ]
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, links[0].name), _plain(NOVEL, links[1].name)],
            properties=links,
        )
        assert len(result.expect().succeeded) == 7
        assert set(server.written[:3]) == {BIBLIO_CONTEXT, BOOK, NOVEL}

    def test_each_write_gets_the_version_of_the_last_write_into_its_data_model(self, server: Server) -> None:
        atlas_map = ATLAS.cls("Map")
        create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL, vre_data_model.data_model(ATLAS, label="Atlas")],
            classes=[_plain(BOOK, TITLE), _plain(atlas_map, TITLE)],
            properties=[_text(TITLE)],
        ).expect()
        versions = {context: options.get("version") for context, options in server.calls}
        assert versions == {
            BIBLIO_CONTEXT: None,
            BOOK: _version(1),
            TITLE: _version(2),
            _card(BOOK, TITLE): _version(3),
            DataModelContext(data_model="atlas"): None,
            atlas_map: _version(1, "atlas"),
            _card(atlas_map, TITLE): _version(2, "atlas"),
        }
        assert server.options("project") == [HANDLE] * 7

    def test_after_a_failure_the_next_write_has_no_version(self, server: Server) -> None:
        server.outcomes[NOVEL] = Failure(Conflict(context=NOVEL))
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(x) for x in (BOOK, NOVEL, BIBLIO.cls("Map"))],
        )
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(BOOK),
                Failure(Conflict(context=NOVEL)),
                _created(BIBLIO.cls("Map")),
            )
        )
        assert server.options("version") == [None, _version(1), _version(2), None]

    def test_the_display_order_is_the_order_of_the_input(self, server: Server) -> None:
        create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, NOTE, TITLE)],
            properties=[_text(TITLE), _text(NOTE)],
        ).expect()
        positions = {context: options["position"] for context, options in server.calls if "position" in options}
        assert positions == {_card(BOOK, NOTE): 0, _card(BOOK, TITLE): 1}

    def test_a_property_gets_the_handle_of_its_controlled_vocabulary(self, server: Server) -> None:
        genres = ControlledVocabularyHandle(server=SESSION.server, shortcode=SHORTCODE, name="genres", iri="iri")
        server.vocabularies = {"genres": genres}
        genre = vre_data_model.controlled_vocabulary_property(
            BIBLIO.prop("genre"),
            label=LABEL,
            controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres"),
        )
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], properties=[genre, _text(TITLE)]
        )
        assert len(result.expect().succeeded) == 3
        assert server.options("vocabulary") == [None, genres, None]

    def test_an_input_without_a_controlled_vocabulary_does_not_read_them(self, server: Server) -> None:
        create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL]).expect()
        server.read_vocabularies.assert_not_called()


class TestExistingItems:
    def test_a_second_run_writes_nothing(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {TITLE: 0}}, properties=(TITLE,))
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK, TITLE)], properties=[_text(TITLE)]
        )
        assert result == Success(
            _report(
                EXISTING_BIBLIO,
                _existing(BOOK),
                Success(Existing(context=_card(BOOK, TITLE))),
                _existing(TITLE),
            )
        )
        assert server.calls == []

    def test_a_class_that_exists_gets_its_missing_cardinalities(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {TITLE: 0, BIBLIO.prop("old"): 6}}, properties=(TITLE,))
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, BIBLIO.prop("subtitle"), TITLE, NOTE)],
            properties=[_text(NOTE), _text(BIBLIO.prop("subtitle"))],
        )
        assert result == Success(
            _report(
                EXISTING_BIBLIO,
                _existing(BOOK),
                Success(Existing(context=_card(BOOK, TITLE))),
                _created(NOTE),
                _written(_card(BOOK, NOTE)),
                _created(BIBLIO.prop("subtitle")),
                _written(_card(BOOK, BIBLIO.prop("subtitle"))),
            )
        )
        assert server.options("version") == [_version(0), _version(1), _version(2), _version(3)]
        positions = {context: options["position"] for context, options in server.calls if "position" in options}
        assert positions == {_card(BOOK, BIBLIO.prop("subtitle")): 7, _card(BOOK, NOTE): 8}

    def test_a_class_can_go_into_a_data_model_that_is_not_in_the_input(self, server: Server) -> None:
        server.has(data_models=("biblio",), properties=(TITLE,))
        result = create_or_skip_data_model(SESSION, SHORTCODE, classes=[_plain(BOOK, TITLE)])
        assert result == Success(_report(_created(BOOK), _written(_card(BOOK, TITLE))))
        assert server.options("version") == [None, _version(1)]

    def test_a_failed_new_super_class_does_not_block_a_class_that_exists(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {}})
        rejected = Failure(Rejected(context=NOVEL, reason="no"))
        server.outcomes[NOVEL] = rejected
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, classes=[_plain(NOVEL), _plain(BOOK, project_super_classes=[NOVEL])]
        )
        assert result == Success(_report(rejected, _existing(BOOK)))

    @pytest.mark.parametrize("context", [BIBLIO_CONTEXT, BOOK, TITLE])
    def test_an_item_that_appears_during_the_run_exists(self, server: Server, context: Context) -> None:
        server.outcomes[context] = Failure(AlreadyExists(context=context, iri="iri"))
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK, TITLE)], properties=[_text(TITLE)]
        )
        outcomes = {x.step: x.outcome for x in result.expect().entries}
        assert outcomes.pop(context) == Success(Existing(context=context, iri="iri"))
        assert all(isinstance(x, Success) and not isinstance(x.value, Existing) for x in outcomes.values())


class TestPartOf:
    CUSTOM = vre_data_model.part_of(
        target=BOOK,
        is_part_of=vre_data_model.is_part_of_property(
            BIBLIO.prop("isPartOfBook"), label=LABEL, visibility=Visibility.PRIVATE
        ),
        seqnum=vre_data_model.seqnum_property(BIBLIO.prop("position"), label=LABEL),
    )

    def test_the_default_properties(self, server: Server) -> None:
        page = _image(PAGE, TITLE, part_of=vre_data_model.part_of(target=BOOK))
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[page, _plain(BOOK)],
            properties=[_text(TITLE)],
        )
        built_in = names(KNORA_API_NAME)
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(PAGE),
                _written(_card(PAGE, built_in.prop("isPartOf"))),
                _written(_card(PAGE, built_in.prop("seqnum"))),
                _created(BOOK),
                _created(TITLE),
                _written(_card(PAGE, TITLE)),
            )
        )
        positions = {context: options["position"] for context, options in server.calls if "position" in options}
        assert positions == {
            _card(PAGE, TITLE): 0,
            _card(PAGE, built_in.prop("isPartOf")): 1,
            _card(PAGE, built_in.prop("seqnum")): 2,
        }

    @pytest.mark.usefixtures("server")
    def test_two_classes_share_the_custom_properties(self) -> None:
        plate = BIBLIO.cls("Plate")
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_image(PAGE, part_of=self.CUSTOM), _image(plate, part_of=self.CUSTOM), _plain(BOOK)],
        )
        is_part_of, seqnum = BIBLIO.prop("isPartOfBook"), BIBLIO.prop("position")
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(PAGE),
                _created(plate),
                _created(BOOK),
                _created(is_part_of),
                _written(_vis(is_part_of)),
                _written(_card(PAGE, is_part_of)),
                _written(_card(plate, is_part_of)),
                _created(seqnum),
                _written(_card(PAGE, seqnum)),
                _written(_card(plate, seqnum)),
            )
        )

    def test_a_failed_target_blocks_the_custom_link(self, server: Server) -> None:
        rejected = Failure(Rejected(context=BOOK, reason="no"))
        server.outcomes[BOOK] = rejected
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK), _image(PAGE, part_of=self.CUSTOM)],
        )
        is_part_of, seqnum = BIBLIO.prop("isPartOfBook"), BIBLIO.prop("position")
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                rejected,
                _blocked(is_part_of, BOOK),
                _blocked(_vis(is_part_of), is_part_of),
                _created(PAGE),
                _blocked(_card(PAGE, is_part_of), is_part_of),
                _created(seqnum),
                _written(_card(PAGE, seqnum)),
            )
        )


class TestVisibility:
    FILES = FileVisibilityContext(class_name=PAGE)
    FILE_TARGET = VisibilityTarget(class_name=PAGE, property_name=names(KNORA_API_NAME).prop("hasStillImageFileValue"))

    @pytest.mark.usefixtures("server")
    def test_each_visibility_comes_directly_after_its_item(self) -> None:
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[
                _image(PAGE, visibility=Visibility.PRIVATE),
                _image(BIBLIO.cls("Scan"), project_super_classes=[PAGE], file_visibility=FileVisibility.LIMITED_VIEW),
                _image(BIBLIO.cls("Plate"), file_visibility=FileVisibility.PUBLIC),
            ],
            properties=[_text(TITLE, visibility=Visibility.PRIVATE), _text(NOTE)],
        )
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(PAGE),
                _written(_vis(PAGE)),
                _written(self.FILES),
                _created(BIBLIO.cls("Scan")),
                _written(FileVisibilityContext(class_name=BIBLIO.cls("Scan"))),
                _created(BIBLIO.cls("Plate")),
                _created(TITLE),
                _written(_vis(TITLE)),
                _created(NOTE),
            )
        )

    @pytest.mark.usefixtures("server")
    def test_a_visibility_comes_before_the_items_that_need_its_item(self) -> None:
        subtitle = BIBLIO.prop("subtitle")
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(NOVEL, project_super_classes=[BOOK]), _plain(BOOK, visibility=Visibility.PRIVATE)],
            properties=[
                _text(subtitle, project_super_properties=[TITLE]),
                _text(TITLE, visibility=Visibility.PRIVATE),
            ],
        )
        assert result == Success(
            _report(
                CREATED_BIBLIO,
                _created(BOOK),
                _written(_vis(BOOK)),
                _created(NOVEL),
                _created(TITLE),
                _written(_vis(TITLE)),
                _created(subtitle),
            )
        )

    def test_a_visibility_that_appears_during_the_run_exists(self, server: Server) -> None:
        server.outcomes[_vis(BOOK)] = Failure(AlreadyExists(context=_vis(BOOK)))
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK, visibility=Visibility.PRIVATE)]
        )
        assert result == Success(_report(CREATED_BIBLIO, _created(BOOK), Success(Existing(context=_vis(BOOK)))))

    def test_a_failed_visibility_blocks_nothing(self, server: Server) -> None:
        problem = Failure(VisibilityMismatch(context=_vis(BOOK)))
        server.outcomes[_vis(BOOK)] = problem
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, TITLE, visibility=Visibility.PRIVATE)],
            properties=[_text(TITLE)],
        )
        assert result == Success(
            _report(CREATED_BIBLIO, _created(BOOK), problem, _created(TITLE), _written(_card(BOOK, TITLE)))
        )

    def test_a_failed_class_blocks_its_visibility(self, server: Server) -> None:
        rejected = Failure(Rejected(context=BOOK, reason="no"))
        server.outcomes[BOOK] = rejected
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK, visibility=Visibility.PRIVATE)]
        )
        assert result == Success(_report(CREATED_BIBLIO, rejected, _blocked(_vis(BOOK), BOOK)))

    def test_the_visibilities_of_items_that_exist(self, server: Server) -> None:
        diary, letter, scan = BIBLIO.cls("Diary"), BIBLIO.cls("Letter"), BIBLIO.cls("Scan")
        server.has(
            data_models=("biblio",), classes={BOOK: {}, diary: {}, letter: {}, PAGE: {}, scan: {}}, properties=(TITLE,)
        )
        server.visibilities = Success(
            {
                VisibilityTarget(class_name=BOOK): frozenset(GRANTS[Visibility.PRIVATE]),
                VisibilityTarget(class_name=letter): frozenset(GRANTS[Visibility.PRIVATE]),
                VisibilityTarget(class_name=PAGE): frozenset(GRANTS[Visibility.PUBLIC]),
                self.FILE_TARGET: frozenset(GRANTS[FileVisibility.LIMITED_VIEW]),
                VisibilityTarget(property_name=TITLE): frozenset(GRANTS[Visibility.PUBLIC]),
            }
        )
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            classes=[
                _plain(BOOK, visibility=Visibility.PRIVATE),
                _plain(diary, visibility=Visibility.PRIVATE),
                _plain(letter),
                _image(PAGE),
                _image(scan),
            ],
            properties=[_text(TITLE, visibility=Visibility.PRIVATE)],
        )
        assert result == Success(
            _report(
                _existing(BOOK),
                Success(Existing(context=_vis(BOOK))),
                _existing(diary),
                _written(_vis(diary)),
                _existing(letter),
                Failure(VisibilityMismatch(context=_vis(letter))),
                _existing(PAGE),
                Failure(VisibilityMismatch(context=self.FILES)),
                _existing(scan),
                _existing(TITLE),
                Failure(VisibilityMismatch(context=_vis(TITLE))),
            )
        )
        assert server.written == [_vis(diary)]

    def test_a_user_who_cannot_read_the_visibilities(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {}, NOVEL: {}})
        server.visibilities = Failure(MissingRight(context=PermissionSettingsContext(shortcode=SHORTCODE)))
        missing_right = Failure(MissingRight(context=_vis(NOVEL), needs=RequiredRole.PROJECT_ADMIN))
        server.outcomes[_vis(NOVEL)] = missing_right
        result = create_or_skip_data_model(
            SESSION, SHORTCODE, classes=[_plain(BOOK), _plain(NOVEL, visibility=Visibility.PRIVATE)]
        )
        assert result == Success(_report(_existing(BOOK), _existing(NOVEL), missing_right))


@pytest.mark.parametrize(
    "problem",
    [
        Rejected(context=TITLE, reason="no"),
        MissingRight(context=TITLE, needs=RequiredRole.PROJECT_ADMIN),
        Conflict(context=TITLE),
        NotFound(context=TITLE),
    ],
)
def test_a_failed_property_blocks_only_its_cardinalities(server: Server, problem: DataModelProblem) -> None:
    server.outcomes[TITLE] = Failure(problem)
    result = create_or_skip_data_model(
        SESSION,
        SHORTCODE,
        data_models=[BIBLIO_MODEL],
        classes=[_plain(BOOK, TITLE, NOTE)],
        properties=[_text(TITLE), _text(NOTE)],
    )
    assert result == Success(
        _report(
            CREATED_BIBLIO,
            _created(BOOK),
            Failure(problem),
            _blocked(_card(BOOK, TITLE), TITLE),
            _created(NOTE),
            _written(_card(BOOK, NOTE)),
        )
    )


def test_a_failed_data_model_blocks_all_its_items(server: Server) -> None:
    rejected = Failure(Rejected(context=BIBLIO_CONTEXT, reason="no"))
    server.outcomes[BIBLIO_CONTEXT] = rejected
    result = create_or_skip_data_model(
        SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK)], properties=[_text(TITLE)]
    )
    expected = _report(rejected, _blocked(BOOK, BIBLIO_CONTEXT), _blocked(TITLE, BIBLIO_CONTEXT))
    assert result == Success(expected)


def test_a_defect_stops_the_run(server: Server) -> None:
    server.outcomes[TITLE] = DEFECT
    result = create_or_skip_data_model(
        SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], classes=[_plain(BOOK, TITLE)], properties=[_text(TITLE)]
    )
    report = _report(
        CREATED_BIBLIO,
        _created(BOOK),
        Failure(OutcomeUnknown(context=TITLE)),
        _blocked(_card(BOOK, TITLE), None),
    )
    assert result == Failure(Stopped(context=PROJECT, report=report, cause=DEFECT))


class TestBeforeTheFirstWrite:
    def test_all_problems_of_the_input_at_once(self, server: Server) -> None:
        genre = vre_data_model.controlled_vocabulary_property(
            BIBLIO.prop("genre"),
            label=LABEL,
            controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres"),
        )
        scan = _image(BIBLIO.cls("Scan"), file_visibility=FileVisibility.PRIVATE)
        result = create_or_skip_data_model(
            SESSION,
            SHORTCODE,
            data_models=[replace(BIBLIO_MODEL, label="")],
            classes=[_plain(BOOK, TITLE, project_super_classes=[BOOK]), scan],
            properties=[genre],
        )
        problems = (
            ProblemDetails(detail=EmptyValue(field="label"), context=BIBLIO_CONTEXT),
            ProblemDetails(detail=UnresolvedReference(target="biblio:title"), context=BOOK),
            ProblemDetails(detail=UnresolvedReference(target="genres"), context=genre.name),
            ProblemDetails(detail=CircularInheritance(super_name=BOOK), context=BOOK),
            ProblemDetails(detail=NotSupportedYet(feature="the file visibility PRIVATE"), context=scan.name),
        )
        assert result == Failure(InvalidInput(context=PROJECT, problems=problems))
        assert server.calls == []

    def test_the_project_does_not_exist(self, server: Server) -> None:
        server.read_data_models.return_value = Failure(NotFound(context=PROJECT))
        result = create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        assert result == Failure(NotFound(context=PROJECT))
        assert server.calls == []

    def test_the_project_disappears_before_the_read_of_the_vocabularies(self, server: Server) -> None:
        server.read_vocabularies.side_effect = lambda *_: Failure(NotFound(context=PROJECT))
        genre = vre_data_model.controlled_vocabulary_property(
            BIBLIO.prop("genre"),
            label=LABEL,
            controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres"),
        )
        result = create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL], properties=[genre])
        assert result == Failure(NotFound(context=PROJECT))

    def test_a_defect_of_the_read(self, server: Server) -> None:
        defect = MalformedAnswerError("no Turtle")
        server.read_data_models.side_effect = defect
        result = create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=defect))


@pytest.mark.usefixtures("server")
def test_the_progress_has_one_event_for_each_entry() -> None:
    events: list[Progress[Created | Written | Existing, DataModelProblem]] = []
    result = create_or_skip_data_model(
        SESSION,
        SHORTCODE,
        data_models=[BIBLIO_MODEL],
        classes=[_plain(BOOK, TITLE)],
        properties=[_text(TITLE)],
        on_progress=events.append,
    )
    assert tuple(x.entry for x in events) == result.expect().entries
    assert [(x.done, x.total) for x in events] == [(1, 4), (2, 4), (3, 4), (4, 4)]


@pytest.mark.usefixtures("server")
def test_no_items_give_an_empty_report() -> None:
    assert create_or_skip_data_model(SESSION, SHORTCODE) == Success(Report(()))


@pytest.mark.usefixtures("server")
def test_the_types_name_each_problem() -> None:
    result = create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
    assert isinstance(result, Success)
    assert_type(
        result.value,
        Report[Created | Written | Existing, NotFound | MissingRight | Rejected | Conflict | VisibilityMismatch],
    )
    assert_type(result.expect().succeeded, tuple[Created | Written | Existing, ...])


NO_VISIBILITIES = Failure(MissingRight(context=PermissionSettingsContext(shortcode=SHORTCODE)))
GENRE = vre_data_model.controlled_vocabulary_property(
    BIBLIO.prop("genre"), label=LABEL, controlled_vocabulary=vre_data_model.controlled_vocabulary_ref(name="genres")
)


def _preview(
    *,
    missing: tuple[Context, ...] = (),
    existing: tuple[Context, ...] = (),
    problems: tuple[MissingRight | VisibilityMismatch, ...] = (),
) -> Success[DataModelPreview]:
    return Success(DataModelPreview(missing=missing, existing=existing, problems=problems))


class TestValidate:
    INPUT: ClassVar[dict[str, Any]] = {
        "data_models": [BIBLIO_MODEL],
        "classes": [
            _plain(NOVEL, project_super_classes=[BOOK]),
            _plain(BOOK, TITLE, NOTE, visibility=Visibility.PRIVATE),
            _image(PAGE, part_of=TestPartOf.CUSTOM),
        ],
        "properties": [_text(TITLE), _text(NOTE, visibility=Visibility.PRIVATE)],
    }

    def test_an_empty_project(self, server: Server) -> None:
        result = validate_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, TITLE, visibility=Visibility.PRIVATE)],
            properties=[_text(TITLE)],
        )
        assert result == _preview(missing=(BIBLIO_CONTEXT, BOOK, _vis(BOOK), TITLE, _card(BOOK, TITLE)))
        assert result == Success(result.expect())
        assert server.calls == []

    def test_a_part_exists(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {TITLE: 0}}, properties=(TITLE,))
        server.visibilities = Success({VisibilityTarget(class_name=BOOK): frozenset(GRANTS[Visibility.PRIVATE])})
        result = validate_data_model(
            SESSION,
            SHORTCODE,
            data_models=[BIBLIO_MODEL],
            classes=[_plain(BOOK, TITLE, NOTE)],
            properties=[_text(TITLE), _text(NOTE)],
        )
        mismatch = VisibilityMismatch(context=_vis(BOOK))
        assert result == _preview(
            missing=(NOTE, _card(BOOK, NOTE)),
            existing=(BIBLIO_CONTEXT, BOOK, _card(BOOK, TITLE), TITLE),
            problems=(mismatch,),
        )
        assert server.calls == []

    def test_expect_raises_the_first_problem(self, server: Server) -> None:
        server.has(data_models=("biblio",), classes={BOOK: {}, NOVEL: {}})
        private = frozenset(GRANTS[Visibility.PRIVATE])
        server.visibilities = Success({VisibilityTarget(class_name=x): private for x in (BOOK, NOVEL)})
        result = validate_data_model(SESSION, SHORTCODE, classes=[_plain(BOOK), _plain(NOVEL)])
        first, second = (VisibilityMismatch(context=_vis(x)) for x in (BOOK, NOVEL))
        assert result == _preview(existing=(BOOK, NOVEL), problems=(first, second))
        with pytest.raises(VisibilityMismatchError) as raised:
            result.expect()
        assert raised.value.problem == first

    def test_a_user_without_the_right_to_write_what_is_missing(self, server: Server) -> None:
        server.visibilities = NO_VISIBILITIES
        result = validate_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        missing_right = MissingRight(context=PROJECT, needs=RequiredRole.PROJECT_ADMIN)
        assert result == _preview(missing=(BIBLIO_CONTEXT,), problems=(missing_right,))
        with pytest.raises(MissingRightError):
            result.expect()

    def test_a_user_without_rights_needs_none_if_all_items_exist(self, server: Server) -> None:
        server.has(data_models=("biblio",))
        server.visibilities = NO_VISIBILITIES
        result = validate_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        assert result == _preview(existing=(BIBLIO_CONTEXT,))

    @pytest.mark.usefixtures("server")
    def test_no_items(self) -> None:
        assert validate_data_model(SESSION, SHORTCODE) == _preview()

    @pytest.mark.parametrize(
        "on_server",
        [
            {},
            {"data_models": ("biblio",)},
            {"data_models": ("biblio",), "classes": {BOOK: {TITLE: 0}}, "properties": (TITLE,)},
            {
                "data_models": ("biblio",),
                "classes": {BOOK: {TITLE: 0, NOTE: 1}, NOVEL: {}},
                "properties": (TITLE, NOTE, BIBLIO.prop("isPartOfBook")),
            },
        ],
    )
    @pytest.mark.parametrize(
        "visibilities",
        [
            {},
            {
                VisibilityTarget(class_name=BOOK): frozenset(GRANTS[Visibility.PRIVATE]),
                VisibilityTarget(property_name=TITLE): frozenset(GRANTS[Visibility.PRIVATE]),
                VisibilityTarget(property_name=NOTE): frozenset(GRANTS[Visibility.PUBLIC]),
            },
        ],
    )
    def test_the_preview_is_the_report_of_a_run_that_the_server_accepts(
        self,
        server: Server,
        on_server: dict[str, Any],
        visibilities: dict[VisibilityTarget, frozenset[tuple[str, str]]],
    ) -> None:
        server.has(**on_server)
        server.visibilities = Success(visibilities)
        result = validate_data_model(SESSION, SHORTCODE, **self.INPUT)
        assert isinstance(result, Success)
        assert server.calls == []
        report = create_or_skip_data_model(SESSION, SHORTCODE, **self.INPUT).expect_report()
        assert result.value == DataModelPreview(
            missing=tuple(x.context for x in report.succeeded if not isinstance(x, Existing)),
            existing=tuple(x.context for x in report.succeeded if isinstance(x, Existing)),
            problems=report.failed,  # type: ignore[arg-type]  # only the reads find problems here
        )
        assert set(server.written) == set(result.value.missing)

    @pytest.mark.parametrize(
        ("items", "detail"),
        [
            ({"data_models": [replace(BIBLIO_MODEL, label="")]}, EmptyValue(field="label")),
            ({"classes": [_plain(BOOK)]}, UnresolvedReference(target="biblio")),
            ({"data_models": [BIBLIO_MODEL], "properties": [GENRE]}, UnresolvedReference(target="genres")),
            (
                {"data_models": [BIBLIO_MODEL], "classes": [_plain(BOOK, project_super_classes=[BOOK])]},
                CircularInheritance(super_name=BOOK),
            ),
            (
                {"data_models": [BIBLIO_MODEL], "classes": [_image(PAGE, file_visibility=FileVisibility.PRIVATE)]},
                NotSupportedYet(feature="the file visibility PRIVATE"),
            ),
        ],
    )
    def test_an_invalid_input_gives_the_problem_of_the_operation_that_writes(
        self, server: Server, items: dict[str, Any], detail: Any
    ) -> None:
        result = validate_data_model(SESSION, SHORTCODE, **items)
        assert isinstance(result, Failure)
        assert isinstance(result.problem, InvalidInput)
        assert [x.detail for x in result.problem.problems] == [detail]
        assert result == create_or_skip_data_model(SESSION, SHORTCODE, **items)
        assert server.calls == []

    def test_no_project(self, server: Server) -> None:
        server.read_data_models.return_value = Failure(NotFound(context=PROJECT))
        result = validate_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        assert result == Failure(NotFound(context=PROJECT))
        assert result == create_or_skip_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])

    def test_a_defect_of_the_read(self, server: Server) -> None:
        server.read_data_models.side_effect = DEFECT
        result = validate_data_model(SESSION, SHORTCODE, data_models=[BIBLIO_MODEL])
        assert result == Failure(Stopped(context=PROJECT, report=Report(()), cause=DEFECT))

    @pytest.mark.usefixtures("server")
    def test_the_types_name_each_problem(self) -> None:
        result = validate_data_model(SESSION, SHORTCODE)
        if isinstance(result, Failure):
            assert_type(result.problem, InvalidInput | NotFound | Stopped[Never, Never])
            pytest.fail("the input is valid")
        assert_type(result.value, DataModelPreview)
        assert_type(result.expect(), DataModelPreview)
