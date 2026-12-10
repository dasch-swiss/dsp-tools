from dsp_vre.models.contexts import Context
from dsp_vre.models.contexts import ControlledVocabularyContext
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.contexts import GroupContext
from dsp_vre.models.contexts import LegalSettingsContext
from dsp_vre.models.contexts import MembershipContext
from dsp_vre.models.contexts import NodeContext
from dsp_vre.models.contexts import PermissionSettingsContext
from dsp_vre.models.contexts import ProjectContext
from dsp_vre.models.contexts import ServerContext
from dsp_vre.models.contexts import UserContext
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.problems import sort_problems


def test_contexts_sort_by_kind_in_the_order_of_the_set_up() -> None:
    contexts: list[Context] = [
        ServerContext(server="https://api.dasch.swiss"),
        ProjectContext(shortcode="0854"),
        LegalSettingsContext(shortcode="0854"),
        PermissionSettingsContext(shortcode="0854"),
        ControlledVocabularyContext(controlled_vocabulary="colours"),
        NodeContext(node="red"),
        GroupContext(group="editors"),
        UserContext(username="jdoe"),
        MembershipContext(shortcode="0854", username="jdoe"),
        DataModelContext(data_model="biblio"),
        PropertyName(data_model="biblio", name="title"),
        ClassName(data_model="biblio", name="Book"),
    ]
    problems = [ProblemDetails(detail=EmptyValue(field="name"), context=context) for context in contexts]
    assert sort_problems(problems[::-1]) == tuple(problems)


def test_problem_without_context_comes_first() -> None:
    with_context = ProblemDetails(detail=EmptyValue(field="name"), context=ServerContext(server="a"))
    without_context = ProblemDetails(detail=EmptyValue(field="name"))
    assert sort_problems([with_context, without_context]) == (without_context, with_context)


def test_same_kind_sorts_by_fields_then_by_detail() -> None:
    book_label = ProblemDetails(detail=EmptyValue(field="label"), context=ClassName(data_model="biblio", name="Book"))
    book_name = ProblemDetails(detail=EmptyValue(field="name"), context=ClassName(data_model="biblio", name="Book"))
    page = ProblemDetails(detail=EmptyValue(field="label"), context=ClassName(data_model="biblio", name="Page"))
    assert sort_problems([page, book_name, book_label]) == (book_label, book_name, page)
