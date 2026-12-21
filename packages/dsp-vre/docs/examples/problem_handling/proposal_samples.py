"""
The results of `samples.py`, as the operations of the proposal return them: one `Result`, problems in 4 categories.
"""

from proposal_stubs import ProblemGroups
from proposal_stubs import Result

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
data_model_bad_input = Result(
    problems=ProblemGroups(
        input=(
            _problem(
                vre_results.InvalidFormat(field="name", value="bib lio"),
                vre_results.DataModelContext(data_model="bib lio"),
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
)

# `add_data_model`: the data model and one class exist. The server rejects one class.
# The property that links to the rejected class is also rejected.
data_model_partial_write = Result(
    created=(
        _created(TITLE, "http://api.dasch.swiss/ontology/4123/biblio/v2#title"),
        _created(HAS_AUTHOR, "http://api.dasch.swiss/ontology/4123/biblio/v2#hasAuthor"),
        _created(BOOK, "http://api.dasch.swiss/ontology/4123/biblio/v2#Book"),
    ),
    skipped=(
        vre_results.SkippedItem(context=vre_results.DataModelContext(data_model="biblio")),
        vre_results.SkippedItem(context=PAGE),
    ),
    problems=ProblemGroups(
        server=(
            _problem(vre_results.RejectedByServer(reason="Duplicate label 'Letter' in the ontology"), LETTER),
            _problem(vre_results.RejectedByServer(reason="The object class biblio:Letter does not exist"), HAS_AUTHOR),
        )
    ),
)

# `add_data_model`: the project does not exist.
data_model_no_project = Result(
    problems=ProblemGroups(
        not_found=(_problem(vre_results.NotFound(), vre_results.ProjectContext(shortcode=SHORTCODE)),)
    )
)

# `add_data_model`: the server does not answer.
data_model_server_down = Result(
    problems=ProblemGroups(
        server=(_problem(vre_results.ServerUnreachable(), vre_results.ServerContext(server="https://api.dasch.swiss")),)
    )
)

# `create_project`: the project exists.
project_exists = Result(
    problems=ProblemGroups(
        conflict=(_problem(vre_results.AlreadyExists(), vre_results.ProjectContext(shortcode=SHORTCODE)),)
    )
)

# `add_membership`: one membership is written. One user on the server has another email.
# The group 'reviewers' does not exist on the server.
# The user of the session cannot add a membership to the second project.
membership_mismatch = Result(
    created=(
        _created(vre_results.MembershipContext(shortcode=SHORTCODE, username="editor"), "http://rdfh.ch/users/ed"),
    ),
    problems=ProblemGroups(
        input=(
            _problem(
                vre_results.UnresolvedReference(target="reviewers"),
                vre_results.MembershipContext(shortcode=SHORTCODE, username="editor"),
            ),
        ),
        conflict=(
            _problem(
                vre_results.UserMismatch(username="reader", email="reader@example.com"),
                vre_results.UserContext(username="reader"),
            ),
        ),
        server=(
            _problem(
                vre_results.MissingRight(operation=vre_permissions.Operation.ADD_MEMBERSHIP),
                vre_results.MembershipContext(shortcode="0801", username="editor"),
            ),
        ),
    ),
)

# `add_group`: all groups are written or exist.
groups_ok = Result(
    created=(_created(vre_results.GroupContext(group="editors"), "http://rdfh.ch/groups/4123/editors"),),
    skipped=(vre_results.SkippedItem(context=vre_results.GroupContext(group="readers")),),
)

DATA_MODEL_SAMPLES: dict[str, Result] = {
    "data_model_bad_input": data_model_bad_input,
    "data_model_partial_write": data_model_partial_write,
    "data_model_no_project": data_model_no_project,
    "data_model_server_down": data_model_server_down,
}

SET_UP_SAMPLES: dict[str, Result] = {
    "groups_ok": groups_ok,
    "membership_mismatch": membership_mismatch,
    **DATA_MODEL_SAMPLES,
}
