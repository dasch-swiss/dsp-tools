import pytest

from dsp_vre.data_model import data_models
from dsp_vre.data_model.models.data_model import DataModel
from dsp_vre.models.contexts import DataModelContext
from dsp_vre.models.problem_types import EmptyValue
from dsp_vre.models.problem_types import InvalidFormat
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.names import names

CONTEXT = DataModelContext(data_model="biblio")


def test_factory() -> None:
    expected = DataModel(name="biblio", label="Bibliography", comment="Books")
    assert data_models.data_model(names("biblio"), label="Bibliography", comment="Books") == expected


def test_factory_string_for_names_raises() -> None:
    with pytest.raises(TypeError, match="names expects DataModelNames"):
        data_models.data_model("biblio", label="Bibliography")  # type: ignore[arg-type]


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
