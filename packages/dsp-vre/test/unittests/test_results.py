import inspect
from dataclasses import fields

from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.results import CreatedItem
from dsp_vre.models.results import ItemDone
from dsp_vre.models.results import PartialSuccess
from dsp_vre.models.results import ProgressStep
from dsp_vre.models.results import SkippedItem
from dsp_vre.models.results import StepFinished
from dsp_vre.models.results import StepStarted
from dsp_vre.models.results import Success
from dsp_vre.models.results import UpdatedItem
from dsp_vre.set_up import add_to_project
from dsp_vre.set_up import set_up_project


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


def test_set_up_project_has_no_option_for_an_existing_project() -> None:
    assert "fail_if_project_exists" not in inspect.signature(set_up_project).parameters


def test_add_to_project_takes_the_shortcode_instead_of_the_project() -> None:
    set_up_parameters = set(inspect.signature(set_up_project).parameters)
    add_parameters = set(inspect.signature(add_to_project).parameters)
    assert add_parameters == set_up_parameters - {"project"} | {"shortcode"}


def test_the_steps_are_in_the_order_of_the_writes() -> None:
    assert [step.name for step in ProgressStep] == [
        "VALIDATION",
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
