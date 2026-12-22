from dsp_vre._data_model import classes
from dsp_vre._data_model.validation import input_problems
from dsp_vre._models.complete_input import ExistingItems
from dsp_vre._models.complete_input import ProjectInput
from dsp_vre._models.problem_types import MissingLanguage
from dsp_vre._models.problem_types import NotSupportedYet
from dsp_vre._models.problems import ProblemDetails
from dsp_vre._models.texts import Label
from dsp_vre._names import names
from dsp_vre._permissions.models.visibility import FileVisibility


def test_an_input_without_problems() -> None:
    assert input_problems(ProjectInput(shortcode="0854"), ExistingItems()) == ()


def test_the_problems_of_an_item_across_items_and_of_unsupported_features() -> None:
    book = classes.plain_class(names("biblio").cls("Book"), label=Label())
    scan = classes.document_class(
        names("biblio").cls("Scan"), label=Label(en="Scan"), file_visibility=FileVisibility.PRIVATE
    )
    problems = input_problems(ProjectInput(shortcode="0854", classes=(book, scan)), ExistingItems())
    assert ProblemDetails(detail=MissingLanguage(field="label"), context=book.name) in problems
    assert ProblemDetails(detail=NotSupportedYet(feature="the file visibility PRIVATE"), context=scan.name) in problems
