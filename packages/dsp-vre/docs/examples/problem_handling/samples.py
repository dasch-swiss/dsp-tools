"""
Sample results of the operations, built from the real problem kinds of `vre_results`.

The input problems give a `Failure` before any write. The problems of the server come during the writes,
thus they give a `PartialSuccess` if some items are written.
"""

from dsp_vre import vre_data_model
from dsp_vre import vre_permissions
from dsp_vre import vre_results
from dsp_vre import vre_texts

SHORTCODE = "4123"
biblio = vre_data_model.names("biblio")

BOOK = biblio.cls("Book")
PAGE = biblio.cls("Page")
LETTER = biblio.cls("Letter")
PLATE = biblio.cls("Plate")
AUTHOR = biblio.cls("Author")
TITLE = biblio.prop("title")
HAS_AUTHOR = biblio.prop("hasAuthor")


def _problem(detail: vre_results.ProblemType, context: vre_results.Context | None) -> vre_results.ProblemDetails:
    return vre_results.ProblemDetails(detail=detail, context=context)


def _created(context: vre_results.Context, iri: str) -> vre_results.CreatedItem:
    return vre_results.CreatedItem(context=context, iri=iri)


# `add_data_model`: the validation of the input finds problems. Nothing is written.
data_model_bad_input = vre_results.Failure(
    problems=(
        _problem(
            vre_results.InvalidFormat(field="name", value="bib lio"), vre_results.DataModelContext(data_model="bib lio")
        ),
        _problem(vre_results.MissingLanguage(field="label"), BOOK),
        _problem(vre_results.EmptyText(field="comment", language=vre_texts.Language.DE), PAGE),
        _problem(vre_results.CircularInheritance(super_name=LETTER), AUTHOR),
        _problem(vre_results.DuplicateCardinality(property_name=TITLE), BOOK),
        # the class names the seqnum property of its `part_of` in its cardinalities
        _problem(vre_results.PartOfPropertyInCardinalities(property="biblio:pageNumber"), PAGE),
        _problem(vre_results.PartOfTargetNotPlain(target="biblio:Plate"), PAGE),
        _problem(vre_results.IsPartOfWithSeveralTargets(property="biblio:isPartOf", targets="Book, Letter"), PAGE),
        _problem(vre_results.LinkTargetWithoutFile(target="biblio:Author"), PLATE),
        _problem(vre_results.UnresolvedReference(target="biblio:hasPublisher"), BOOK),
        _problem(vre_results.NotSupportedYet(feature="the file visibility PRIVATE"), PLATE),
    )
)

# `add_data_model`: the data model and one class exist. The server rejects one class.
# The property that links to the rejected class is also rejected.
data_model_partial_write = vre_results.PartialSuccess(
    created=(
        _created(TITLE, "http://api.dasch.swiss/ontology/4123/biblio/v2#title"),
        _created(HAS_AUTHOR, "http://api.dasch.swiss/ontology/4123/biblio/v2#hasAuthor"),
        _created(BOOK, "http://api.dasch.swiss/ontology/4123/biblio/v2#Book"),
    ),
    skipped=(
        vre_results.SkippedItem(context=vre_results.DataModelContext(data_model="biblio")),
        vre_results.SkippedItem(context=PAGE),
    ),
    failed=(
        _problem(vre_results.RejectedByServer(reason="Duplicate label 'Letter' in the ontology"), LETTER),
        _problem(vre_results.RejectedByServer(reason="The object class biblio:Letter does not exist"), HAS_AUTHOR),
    ),
)

# `add_data_model`: the project does not exist.
data_model_no_project = vre_results.Failure(
    problems=(_problem(vre_results.NotFound(), vre_results.ProjectContext(shortcode=SHORTCODE)),)
)

# `add_data_model`: the server does not answer.
data_model_server_down = vre_results.Failure(
    problems=(_problem(vre_results.ServerUnreachable(), vre_results.ServerContext(server="https://api.dasch.swiss")),)
)

# `create_project`: the project exists.
project_exists = vre_results.Failure(
    problems=(_problem(vre_results.AlreadyExists(), vre_results.ProjectContext(shortcode=SHORTCODE)),)
)

# `add_membership`: one membership is written. One user on the server has another email.
# The group 'reviewers' does not exist on the server.
# The user of the session cannot add a membership to the second project.
membership_mismatch = vre_results.PartialSuccess(
    created=(
        _created(vre_results.MembershipContext(shortcode=SHORTCODE, username="editor"), "http://rdfh.ch/users/ed"),
    ),
    failed=(
        _problem(
            vre_results.UserMismatch(username="reader", email="reader@example.com"),
            vre_results.UserContext(username="reader"),
        ),
        _problem(
            vre_results.UnresolvedReference(target="reviewers"),
            vre_results.MembershipContext(shortcode=SHORTCODE, username="editor"),
        ),
        _problem(
            vre_results.MissingRight(operation=vre_permissions.Operation.ADD_MEMBERSHIP),
            vre_results.MembershipContext(shortcode="0801", username="editor"),
        ),
    ),
)

# `add_group`: all groups are written or exist.
groups_ok = vre_results.Success(
    created=(_created(vre_results.GroupContext(group="editors"), "http://rdfh.ch/groups/4123/editors"),),
    skipped=(vre_results.SkippedItem(context=vre_results.GroupContext(group="readers")),),
)

DATA_MODEL_SAMPLES: dict[str, vre_results.Result] = {
    "data_model_bad_input": data_model_bad_input,
    "data_model_partial_write": data_model_partial_write,
    "data_model_no_project": data_model_no_project,
    "data_model_server_down": data_model_server_down,
}

SET_UP_SAMPLES: dict[str, vre_results.Result] = {
    "groups_ok": groups_ok,
    "membership_mismatch": membership_mismatch,
    **DATA_MODEL_SAMPLES,
}
