from dsp_vre.data_model import cardinalities
from dsp_vre.data_model.models import DataModel
from dsp_vre.data_model.models import Labels
from dsp_vre.data_model.models import PlainClass
from dsp_vre.data_model.models import TextOneLineProperty
from dsp_vre.data_model.refs import refs
from dsp_vre.validation.validation_results import Problem

biblio = refs("biblio")
TITLE = TextOneLineProperty(name="title", labels=Labels(en="Title"))


def test_valid_class() -> None:
    book = PlainClass(name="Book", labels=Labels(en="Book"), cardinalities=(cardinalities.one(biblio.prop("title")),))
    assert book.validate() == ()


def test_class_without_label() -> None:
    assert PlainClass(name="Book", labels=Labels()).validate() == (
        Problem(field="Book.labels", message="Needs at least one language."),
    )


def test_class_with_empty_label() -> None:
    assert PlainClass(name="Book", labels=Labels(en="Book", de="")).validate() == (
        Problem(field="Book.labels.de", message="Must not be empty."),
    )


def test_property_with_two_cardinalities() -> None:
    title = biblio.prop("title")
    book = PlainClass(
        name="Book",
        labels=Labels(en="Book"),
        cardinalities=(cardinalities.one(title), cardinalities.zero_or_more(title)),
    )
    assert book.validate() == (
        Problem(field="Book.cardinalities", message="Property 'title' has more than one cardinality."),
    )


def test_data_model_collects_all_problems() -> None:
    book = PlainClass(name="Book", labels=Labels(), cardinalities=(cardinalities.one(biblio.prop("author")),))
    model = DataModel(name="biblio", label="Bibliography", classes=(book,), properties=(TITLE,))
    assert model.validate() == (
        Problem(field="Book.labels", message="Needs at least one language."),
        Problem(field="Book.cardinalities", message="Property 'author' is not in the data model."),
    )


def test_data_model_leaves_references_to_other_data_models_to_the_complete_input() -> None:
    book = PlainClass(
        name="Book", labels=Labels(en="Book"), cardinalities=(cardinalities.one(refs("other").prop("x")),)
    )
    assert DataModel(name="biblio", label="Bibliography", classes=(book,)).validate() == ()
