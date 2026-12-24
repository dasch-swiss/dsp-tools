from dsp_vre import vre_data_model
from dsp_vre import vre_results
from dsp_vre import vre_session
from dsp_vre import vre_texts

session = vre_session.connect(server="http://localhost:3333", email="root@example.com", password="test").expect()

biblio = vre_data_model.names("biblio")
title = vre_data_model.text_one_line_property(biblio.prop("hasTitle"), label=vre_texts.label(en="Title"))
book = vre_data_model.plain_class(
    biblio.cls("Book"),
    label=vre_texts.label(en="Book"),
    cardinalities=[vre_data_model.one_cardinality(title.name)],
)

match vre_data_model.validate_data_model(session, "4123", properties=[title], classes=[book]):
    case vre_results.Success(preview):
        for context in preview.missing:
            print(f"would write: {context.to_string()}")
        for context in preview.existing:
            print(f"exists: {context.to_string()}")
        for problem in preview.problems:
            print(problem.to_string())
    case vre_results.Failure(problem):
        print(problem.to_string())
