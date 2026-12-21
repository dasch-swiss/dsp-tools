from dsp_vre import vre_data_model
from dsp_vre import vre_texts

biblio = vre_data_model.names("biblio")
biblio.cls("Book")  # ClassName(data_model="biblio", name="Book")
biblio.prop("title")  # PropertyName(data_model="biblio", name="title")

vre_data_model.data_model(biblio, label="Bibliography")
vre_data_model.text_one_line_property(biblio.prop("title"), label=vre_texts.label(en="Title"))
vre_data_model.plain_class(biblio.cls("Book"), label=vre_texts.label(en="Book"))
