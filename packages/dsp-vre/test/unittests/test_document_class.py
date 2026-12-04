import pytest

from dsp_vre.data_model import cardinalities
from dsp_vre.data_model import classes
from dsp_vre.data_model.models.classes import DocumentClass
from dsp_vre.models.names import ClassName
from dsp_vre.models.names import PropertyName
from dsp_vre.models.problem_types import DuplicateCardinality
from dsp_vre.models.problem_types import FileVisibilityOnPrivateClass
from dsp_vre.models.problem_types import LimitedViewNotAllowed
from dsp_vre.models.problem_types import MissingLanguage
from dsp_vre.models.problems import ProblemDetails
from dsp_vre.models.refs import ExternalIri
from dsp_vre.models.texts import Comments
from dsp_vre.models.texts import Labels
from dsp_vre.permissions.models.visibility import FileVisibility
from dsp_vre.permissions.models.visibility import Visibility

NAME = ClassName(data_model="biblio", name="Letter")
TITLE = PropertyName(data_model="biblio", name="title")
NOTE = PropertyName(data_model="biblio", name="note")
CRM_DOCUMENT = ExternalIri(iri="http://www.cidoc-crm.org/cidoc-crm/E31_Document")


def test_document_builds_name_and_converts_sequences() -> None:
    result = classes.document(
        data_model="biblio",
        name="Letter",
        labels=Labels(en="Letter"),
        external_mappings=[CRM_DOCUMENT],
        cardinalities=[cardinalities.one(TITLE)],
    )
    expected = DocumentClass(
        name=NAME,
        labels=Labels(en="Letter"),
        external_mappings=(CRM_DOCUMENT,),
        cardinalities=(cardinalities.one(TITLE),),
    )
    assert result == expected


def test_document_string_for_sequence_raises() -> None:
    with pytest.raises(TypeError, match="project_super_classes expects"):
        classes.document(data_model="biblio", name="Letter", labels=Labels(en="Letter"), project_super_classes="Book")  # type: ignore[arg-type]


def test_document_wrong_type_for_file_visibility_raises() -> None:
    with pytest.raises(TypeError, match="file_visibility expects"):
        classes.document(
            data_model="biblio",
            name="Letter",
            labels=Labels(en="Letter"),
            file_visibility=Visibility.PRIVATE,  # type: ignore[arg-type]
        )


def test_as_context_is_the_name() -> None:
    assert DocumentClass(name=NAME, labels=Labels(en="Letter")).as_context() == NAME


def test_valid_document_has_no_problems() -> None:
    cls = DocumentClass(
        name=NAME,
        labels=Labels(en="Letter"),
        comments=Comments(en="A letter."),
        project_super_classes=(ClassName(data_model="biblio", name="Text"),),
        external_mappings=(CRM_DOCUMENT,),
        cardinalities=(cardinalities.one(TITLE), cardinalities.one(NOTE)),
        file_visibility=FileVisibility.PRIVATE,
    )
    assert cls.validate() == ()


def test_duplicate_cardinality_is_one_problem_per_property() -> None:
    cls = DocumentClass(name=NAME, labels=Labels(en="Letter"), cardinalities=(cardinalities.one(TITLE),) * 3)
    assert cls.validate() == (ProblemDetails(detail=DuplicateCardinality(property_name=TITLE), context=NAME),)


def test_limited_view_is_not_allowed() -> None:
    cls = DocumentClass(name=NAME, labels=Labels(en="Letter"), file_visibility=FileVisibility.LIMITED_VIEW)
    assert cls.validate() == (ProblemDetails(detail=LimitedViewNotAllowed(), context=NAME),)


def test_file_visibility_on_private_class() -> None:
    cls = DocumentClass(
        name=NAME, labels=Labels(en="Letter"), visibility=Visibility.PRIVATE, file_visibility=FileVisibility.PUBLIC
    )
    expected = (
        ProblemDetails(detail=FileVisibilityOnPrivateClass(file_visibility=FileVisibility.PUBLIC), context=NAME),
    )
    assert cls.validate() == expected


def test_label_problems_get_the_name_as_context() -> None:
    cls = DocumentClass(name=NAME, labels=Labels())
    assert cls.validate() == (ProblemDetails(detail=MissingLanguage(field="labels"), context=NAME),)
