import pytest

from dsp_vre import vre_data_model
from dsp_vre.vre_data_model import DataModel
from dsp_vre.vre_data_model import names
from dsp_vre.vre_results import DataModelContext
from dsp_vre.vre_results import EmptyValue
from dsp_vre.vre_results import InvalidFormat
from dsp_vre.vre_results import ProblemDetails

CONTEXT = DataModelContext(data_model="biblio")


def test_factory() -> None:
    expected = DataModel(name="biblio", label="Bibliography", comment="Books")
    assert vre_data_model.data_model(names("biblio"), label="Bibliography", comment="Books") == expected


def test_factory_string_for_names_raises() -> None:
    with pytest.raises(TypeError, match="names expects DataModelNames"):
        vre_data_model.data_model("biblio", label="Bibliography")  # type: ignore[arg-type]


def test_wrong_types_raise() -> None:
    with pytest.raises(TypeError, match=r"(?s)name expects.*comment expects"):
        DataModel(name=1, label="Bibliography", comment=2)  # type: ignore[arg-type]


def test_as_context() -> None:
    assert DataModel(name="biblio", label="Bibliography").as_context() == CONTEXT


def test_valid_data_model_has_no_problems() -> None:
    assert DataModel(name="biblio", label="Bibliography", comment="Books").validate() == ()


def test_invalid_data_model() -> None:
    model = DataModel(name="1biblio", label=" ", comment="")
    context = DataModelContext(data_model="1biblio")
    expected = (
        ProblemDetails(detail=InvalidFormat(field="name", value="1biblio"), context=context),
        ProblemDetails(detail=EmptyValue(field="label"), context=context),
        ProblemDetails(detail=EmptyValue(field="comment"), context=context),
    )
    assert model.validate() == expected
