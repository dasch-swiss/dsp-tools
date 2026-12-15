from dataclasses import fields

from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.problem_types import NotFound
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import Failure
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success
from dsp_vre.models.results import UpdatedItem


def test_skipped_item_is_identified_by_its_context() -> None:
    item = SkippedItem(context=ClassName(data_model="biblio", name="Book"))
    assert item.context == ClassName(data_model="biblio", name="Book")


def test_created_item_has_the_iri() -> None:
    item = CreatedItem(context=ProjectContext(shortcode="0854"), iri="http://rdfh.ch/projects/0854")
    assert item.iri == "http://rdfh.ch/projects/0854"


def test_items_have_no_part() -> None:
    assert [f.name for f in fields(SkippedItem)] == ["context"]
    assert [f.name for f in fields(CreatedItem)] == ["context", "iri"]
    assert [f.name for f in fields(UpdatedItem)] == ["context", "iri"]


def test_success_and_partial_success_list_the_updated_items() -> None:
    assert "updated" in {f.name for f in fields(Success)}
    assert "updated" in {f.name for f in fields(PartialSuccess)}


def test_a_step_starts_with_its_total() -> None:
    assert StepStarted(step=ProgressStep.CLASSES, total=2).total == 2


def test_an_item_done_counts_within_its_step() -> None:
    event = ItemDone(step=ProgressStep.CLASSES, done=1, total=2)
    assert (event.step, event.done, event.total) == (ProgressStep.CLASSES, 1, 2)


def test_a_step_finishes_without_counts() -> None:
    assert StepFinished(step=ProgressStep.CLASSES).step == ProgressStep.CLASSES


def test_the_steps_are_in_the_order_of_the_writes() -> None:
    assert [step.name for step in ProgressStep] == [
        "PROJECT",
        "LEGAL_SETTINGS",
        "CONTROLLED_VOCABULARIES",
        "GROUPS",
        "USERS",
        "MEMBERSHIPS",
        "DATA_MODELS",
        "CLASSES",
        "PROPERTIES",
        "CARDINALITIES",
        "PERMISSIONS",
    ]


PROJECT = ProjectContext(shortcode="0854")
PROJECT_IRI = "http://rdfh.ch/projects/0854"
BOOK = ClassName(data_model="biblio", name="Book")
NOT_FOUND = ProblemDetails(detail=NotFound(), context=PROJECT)


def test_created_item_to_string() -> None:
    assert CreatedItem(context=PROJECT, iri=PROJECT_IRI).to_string() == f"shortcode='0854': {PROJECT_IRI}"


def test_created_item_to_dict() -> None:
    item = CreatedItem(context=PROJECT, iri=PROJECT_IRI)
    assert item.to_dict() == {"context": {"shortcode": "0854"}, "iri": PROJECT_IRI}


def test_updated_item_to_string() -> None:
    assert UpdatedItem(context=PROJECT, iri=PROJECT_IRI).to_string() == f"shortcode='0854': {PROJECT_IRI}"


def test_updated_item_to_dict() -> None:
    item = UpdatedItem(context=PROJECT, iri=PROJECT_IRI)
    assert item.to_dict() == {"context": {"shortcode": "0854"}, "iri": PROJECT_IRI}


def test_skipped_item_to_string() -> None:
    assert SkippedItem(context=BOOK).to_string() == "biblio:Book"


def test_skipped_item_to_dict() -> None:
    assert SkippedItem(context=BOOK).to_dict() == {"context": {"data_model": "biblio", "name": "Book"}}


def test_success_to_string_has_a_section_per_non_empty_field() -> None:
    result = Success(created=(CreatedItem(context=PROJECT, iri=PROJECT_IRI),), skipped=(SkippedItem(context=BOOK),))
    assert result.to_string() == f"Created:\n- shortcode='0854': {PROJECT_IRI}\nSkipped:\n- biblio:Book"


def test_empty_success_to_string_is_empty() -> None:
    assert Success().to_string() == ""


def test_success_to_dict_has_the_type_and_all_fields() -> None:
    result = Success(updated=(UpdatedItem(context=PROJECT, iri=PROJECT_IRI),))
    assert result.to_dict() == {
        "type": "Success",
        "created": [],
        "updated": [{"context": {"shortcode": "0854"}, "iri": PROJECT_IRI}],
        "skipped": [],
    }


def test_partial_success_to_string_lists_the_failed_problems() -> None:
    result = PartialSuccess(updated=(UpdatedItem(context=PROJECT, iri=PROJECT_IRI),), failed=(NOT_FOUND,))
    assert result.to_string() == (
        f"Updated:\n- shortcode='0854': {PROJECT_IRI}\n"
        "Failed:\n- shortcode='0854': The item does not exist on the server."
    )


def test_partial_success_to_dict() -> None:
    result = PartialSuccess(skipped=(SkippedItem(context=BOOK),), failed=(NOT_FOUND,))
    assert result.to_dict() == {
        "type": "PartialSuccess",
        "created": [],
        "updated": [],
        "skipped": [{"context": {"data_model": "biblio", "name": "Book"}}],
        "failed": [{"detail": {"type": "NotFound"}, "context": {"shortcode": "0854"}}],
    }


def test_failure_to_string_lists_the_problems() -> None:
    result = Failure(problems=(NOT_FOUND, ProblemDetails(detail=NotFound())))
    assert result.to_string() == (
        "Failed:\n- shortcode='0854': The item does not exist on the server.\n- The item does not exist on the server."
    )


def test_failure_to_dict() -> None:
    assert Failure(problems=(NOT_FOUND,)).to_dict() == {
        "type": "Failure",
        "problems": [{"detail": {"type": "NotFound"}, "context": {"shortcode": "0854"}}],
    }
