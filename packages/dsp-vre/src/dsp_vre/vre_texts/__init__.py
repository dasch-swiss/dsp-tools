"""The texts in one or more languages: labels, comments and descriptions."""

from dsp_vre._models.texts import Comment
from dsp_vre._models.texts import Description
from dsp_vre._models.texts import Label
from dsp_vre._models.texts import Language
from dsp_vre._texts import comment
from dsp_vre._texts import description
from dsp_vre._texts import label

__all__ = [
    "Comment",
    "Description",
    "Label",
    "Language",
    "comment",
    "description",
    "label",
]
