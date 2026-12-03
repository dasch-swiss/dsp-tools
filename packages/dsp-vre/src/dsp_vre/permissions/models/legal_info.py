from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto


class DataLicense(Enum):
    CC_BY = auto()
    # TODO: finish with all licenses in dsp


@dataclass(kw_only=True)
class DataLegalInformation:
    license: DataLicense | None = None
    copyright_holder: str | None = None
    default_authorship: set[str] | None = None

    @classmethod
    def new(cls, *, license: DataLicense, copyright_holder: str, default_authorship: set[str]) -> DataLegalInformation:
        return cls(license=license, copyright_holder=copyright_holder, default_authorship=default_authorship)

    def validate(self):
        pass  # TODO: implement
