from dsp_vre import vre_results
from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_results import CardinalityContext
from dsp_vre.vre_results import Context
from dsp_vre.vre_results import ControlledVocabularyContext
from dsp_vre.vre_results import DataModelContext
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import FileVisibilityContext
from dsp_vre.vre_results import GroupContext
from dsp_vre.vre_results import GroupMembershipContext
from dsp_vre.vre_results import LegalSettingsContext
from dsp_vre.vre_results import MembershipContext
from dsp_vre.vre_results import NodeContext
from dsp_vre.vre_results import PermissionSettingsContext
from dsp_vre.vre_results import ProblemDetails
from dsp_vre.vre_results import ProjectAdminContext
from dsp_vre.vre_results import ProjectContext
from dsp_vre.vre_results import ServerContext
from dsp_vre.vre_results import UserContext
from dsp_vre.vre_results import VisibilityContext
from dsp_vre.vre_results import sort_problems

TITLE = PropertyName(data_model="biblio", name="title")
BOOK = ClassName(data_model="biblio", name="Book")
CONTEXTS: list[Context] = [
    ServerContext(server="https://api.dasch.swiss"),
    ProjectContext(shortcode="0854"),
    LegalSettingsContext(shortcode="0854"),
    PermissionSettingsContext(shortcode="0854"),
    ControlledVocabularyContext(controlled_vocabulary="colours"),
    NodeContext(node="red"),
    GroupContext(group="editors"),
    UserContext(username="jdoe"),
    MembershipContext(shortcode="0854", username="jdoe"),
    ProjectAdminContext(shortcode="0854", username="jdoe"),
    GroupMembershipContext(shortcode="0854", group="editors", username="jdoe"),
    DataModelContext(data_model="biblio"),
    TITLE,
    BOOK,
    VisibilityContext(item=BOOK),
    FileVisibilityContext(class_name=BOOK),
    CardinalityContext(class_name=BOOK, property_name=TITLE),
]


def test_contexts_sort_by_kind_in_the_order_of_the_set_up() -> None:
    problems = [ProblemDetails(detail=EmptyValue(field="name"), context=context) for context in CONTEXTS]
    assert sort_problems(problems[::-1]) == tuple(problems)


def test_each_kind_of_context_can_be_sorted() -> None:
    kinds = {x for x in vre_results.__all__ if x.endswith("Context")} - {"Context"}
    assert {type(x).__name__ for x in CONTEXTS} == kinds | {"PropertyName", "ClassName"}


def test_problem_without_context_comes_first() -> None:
    with_context = ProblemDetails(detail=EmptyValue(field="name"), context=ServerContext(server="a"))
    without_context = ProblemDetails(detail=EmptyValue(field="name"))
    assert sort_problems([with_context, without_context]) == (without_context, with_context)


def test_same_kind_sorts_by_fields_then_by_detail() -> None:
    book_label = ProblemDetails(detail=EmptyValue(field="label"), context=ClassName(data_model="biblio", name="Book"))
    book_name = ProblemDetails(detail=EmptyValue(field="name"), context=ClassName(data_model="biblio", name="Book"))
    page = ProblemDetails(detail=EmptyValue(field="label"), context=ClassName(data_model="biblio", name="Page"))
    assert sort_problems([page, book_name, book_label]) == (book_label, book_name, page)
