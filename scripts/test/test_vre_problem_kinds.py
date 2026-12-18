from __future__ import annotations

from dataclasses import dataclass

import griffe

from scripts.vre_problem_kinds import ProblemKindsExtension
from scripts.vre_problem_kinds import problem_kinds
from scripts.vre_problem_kinds import union_name


@dataclass
class First:
    pass


@dataclass
class Second:
    pass


@dataclass
class Third:
    pass


type Inner = Second | First
type Outer = Inner | Third

_OPERATION = '''
def allowed_operations() -> frozenset[str] | Failure[AllowedOperationsProblem]:
    """Return the operations."""
'''

_SECTION = (
    "The problem kinds of a `Failure` or a `PartialSuccess`:\n\n"
    "- [`RejectedByServer`][dsp_vre._models.problem_types.RejectedByServer]\n"
    "- [`ServerUnreachable`][dsp_vre._models.problem_types.ServerUnreachable]"
)


def test_problem_kinds_of_a_class() -> None:
    assert problem_kinds(First) == ["First"]


def test_problem_kinds_of_nested_aliases_are_sorted_leaves() -> None:
    assert problem_kinds(Outer) == ["First", "Second", "Third"]


def test_union_name_of_a_result_and_of_a_failure() -> None:
    assert union_name("Result[CreateProjectProblem]") == "CreateProjectProblem"
    assert union_name("frozenset[Operation] | Failure[AllowedOperationsProblem]") == "AllowedOperationsProblem"


def test_union_name_of_an_annotation_without_union_is_none() -> None:
    assert union_name("str") is None


def test_extension_appends_the_problem_kinds_to_the_docstring() -> None:
    extensions = griffe.load_extensions(ProblemKindsExtension)
    with griffe.temporary_visited_module(_OPERATION, extensions=extensions) as module:
        docstring = module["allowed_operations"].docstring
        assert docstring is not None
        assert docstring.value == "Return the operations.\n\n" + _SECTION


def test_extension_ignores_a_function_without_union() -> None:
    extensions = griffe.load_extensions(ProblemKindsExtension)
    with griffe.temporary_visited_module('def helper() -> str:\n    """Help."""\n', extensions=extensions) as module:
        docstring = module["helper"].docstring
        assert docstring is not None
        assert docstring.value == "Help."
