"""The same data model, built with constructors only and built with factories, for the design decision."""

from dsp_vre.data_model import cardinalities
from dsp_vre.data_model.models import Cardinality
from dsp_vre.data_model.models import CardinalityNumber
from dsp_vre.data_model.models import ClassRef
from dsp_vre.data_model.models import DataModel
from dsp_vre.data_model.models import ImageClass
from dsp_vre.data_model.models import Labels
from dsp_vre.data_model.models import LinkProperty
from dsp_vre.data_model.models import PlainClass
from dsp_vre.data_model.models import PropertyRef
from dsp_vre.data_model.models import TextOneLineProperty
from dsp_vre.data_model.refs import refs


def _with_constructors() -> DataModel:
    return DataModel(
        name="biblio",
        label="Bibliography",
        properties=(
            TextOneLineProperty(name="title", labels=Labels(en="Title")),
            TextOneLineProperty(name="subtitle", labels=Labels(en="Subtitle")),
            TextOneLineProperty(name="isbn", labels=Labels(en="ISBN")),
            TextOneLineProperty(name="note", labels=Labels(en="Note")),
            LinkProperty(
                name="hasAuthor",
                labels=Labels(en="Author"),
                target_restriction=ClassRef(data_model="biblio", name="Person"),
            ),
        ),
        classes=(
            PlainClass(name="Person", labels=Labels(en="Person")),
            PlainClass(
                name="Book",
                labels=Labels(en="Book"),
                cardinalities=(
                    Cardinality(
                        property=PropertyRef(data_model="biblio", name="title"),
                        cardinality=CardinalityNumber.ONE,
                    ),
                    Cardinality(
                        property=PropertyRef(data_model="biblio", name="subtitle"),
                        cardinality=CardinalityNumber.ZERO_OR_MORE,
                    ),
                    Cardinality(
                        property=PropertyRef(data_model="biblio", name="isbn"),
                        cardinality=CardinalityNumber.ONE,
                    ),
                    Cardinality(
                        property=PropertyRef(data_model="biblio", name="note"),
                        cardinality=CardinalityNumber.ZERO_OR_MORE,
                    ),
                    Cardinality(
                        property=PropertyRef(data_model="biblio", name="hasAuthor"),
                        cardinality=CardinalityNumber.ONE,
                    ),
                ),
            ),
            ImageClass(
                name="Page",
                labels=Labels(en="Page"),
                part_of=ClassRef(data_model="biblio", name="Book"),
            ),
        ),
    )


def _with_factories() -> DataModel:
    biblio = refs("biblio")
    return DataModel(
        name="biblio",
        label="Bibliography",
        properties=(
            TextOneLineProperty(name="title", labels=Labels(en="Title")),
            TextOneLineProperty(name="subtitle", labels=Labels(en="Subtitle")),
            TextOneLineProperty(name="isbn", labels=Labels(en="ISBN")),
            TextOneLineProperty(name="note", labels=Labels(en="Note")),
            LinkProperty(name="hasAuthor", labels=Labels(en="Author"), target_restriction=biblio.cls("Person")),
        ),
        classes=(
            PlainClass(name="Person", labels=Labels(en="Person")),
            PlainClass(
                name="Book",
                labels=Labels(en="Book"),
                cardinalities=(
                    cardinalities.one(biblio.prop("title")),
                    cardinalities.zero_or_more(biblio.prop("subtitle")),
                    cardinalities.one(biblio.prop("isbn")),
                    cardinalities.zero_or_more(biblio.prop("note")),
                    cardinalities.one(biblio.prop("hasAuthor")),
                ),
            ),
            ImageClass(name="Page", labels=Labels(en="Page"), part_of=biblio.cls("Book")),
        ),
    )


def test_both_forms_build_the_same_data_model() -> None:
    assert _with_constructors() == _with_factories()
