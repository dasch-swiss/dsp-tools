from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from enum import auto


@dataclass(frozen=True)
class ValidationResult:
    validation_result: ValidationResultType
    detail: str


class ValidationResultType(Enum):
    VALID = auto()
    INVALID = auto()
