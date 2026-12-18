"""
The problem kinds of each operation of dsp-vre, for its docs.

The return annotation of an operation names its problem union, for example `Result[CreateProjectProblem]`.
mypy checks that the operation returns no other problem kind.
`ProblemKindsExtension` is a griffe extension: the docs build adds the problem kinds to the docstring of each operation.
"""

import re
from typing import Any
from typing import TypeAliasType
from typing import get_args

import griffe

from dsp_vre import vre_results

_UNION_IN_ANNOTATION = re.compile(r"\b(?:Result|Failure)\[(\w+)\]")
_PROBLEM_TYPES_MODULE = "dsp_vre._models.problem_types"


def problem_kinds(kind: object) -> list[str]:
    """The names of the problem kinds in a union, sorted. Nested aliases are resolved."""
    return sorted(set(_leaves(kind)))


def _leaves(kind: object) -> list[str]:
    if isinstance(kind, TypeAliasType):
        return _leaves(kind.__value__)
    if args := get_args(kind):
        return [leaf for arg in args for leaf in _leaves(arg)]
    return [getattr(kind, "__name__", str(kind))]


def union_name(annotation: str) -> str | None:
    """The name of the problem union in a return annotation. `None` if it names none."""
    found = _UNION_IN_ANNOTATION.search(annotation)
    return found.group(1) if found else None


def problems_section(kinds: list[str]) -> str:
    """A Markdown list of the problem kinds. Each one links to its reference."""
    links = "\n".join(f"- [`{kind}`][{_PROBLEM_TYPES_MODULE}.{kind}]" for kind in kinds)
    return f"The problem kinds of a `Failure` or a `PartialSuccess`:\n\n{links}"


class ProblemKindsExtension(griffe.Extension):
    """Append the problem kinds of an operation to its docstring."""

    def on_function_instance(self, *, func: griffe.Function, **kwargs: Any) -> None:  # noqa: ARG002  # the hook gets more arguments than it uses
        if func.returns is None or not (name := union_name(str(func.returns))):
            return
        section = problems_section(problem_kinds(getattr(vre_results, name)))
        if func.docstring is None:
            func.docstring = griffe.Docstring(section, parent=func)
        else:
            func.docstring.value = f"{func.docstring.value}\n\n{section}"
