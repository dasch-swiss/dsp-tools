"""Helper that binds the name of a data model to its references."""

from dataclasses import dataclass

from dsp_vre.data_model.models import ClassRef
from dsp_vre.data_model.models import PropertyRef


@dataclass(frozen=True)
class DataModelRefs:
    data_model: str

    def cls(self, name: str) -> ClassRef:
        return ClassRef(data_model=self.data_model, name=name)

    def prop(self, name: str) -> PropertyRef:
        return PropertyRef(data_model=self.data_model, name=name)


def refs(data_model: str) -> DataModelRefs:
    """Bind the name of a data model, for example `refs("biblio").cls("Book")`."""
    return DataModelRefs(data_model)
