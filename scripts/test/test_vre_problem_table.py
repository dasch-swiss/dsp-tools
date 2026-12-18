from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType

from scripts.vre_problem_table import DOCS_PAGE
from scripts.vre_problem_table import current_table
from scripts.vre_problem_table import operation_problems
from scripts.vre_problem_table import problem_kinds
from scripts.vre_problem_table import table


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
type Single = First


class Result[P]:
    """A stand-in for the result of an operation."""


class Failure[P]:
    """A stand-in for the failure of an operation."""


def operation() -> Result[Outer]:
    raise NotImplementedError


def other() -> str | Failure[Single]:
    raise NotImplementedError


def helper() -> str:
    raise NotImplementedError


def _module() -> ModuleType:
    """A stand-in for a public module of dsp-vre."""
    module = ModuleType("dsp_vre.vre_test")
    vars(module).update(operation=operation, other=other, helper=helper, __all__=["operation", "other", "helper"])
    return module


def test_problem_kinds_of_a_class() -> None:
    assert problem_kinds(First) == ["First"]


def test_problem_kinds_of_nested_aliases_are_sorted_leaves() -> None:
    assert problem_kinds(Outer) == ["First", "Second", "Third"]


def test_operation_problems_finds_the_alias_in_the_return_annotation() -> None:
    aliases = {"Outer": Outer, "Single": Single}
    assert operation_problems(operation, aliases) == ["First", "Second", "Third"]
    assert operation_problems(other, aliases) == ["First"]


def test_operation_problems_of_a_function_without_problems_is_none() -> None:
    assert operation_problems(helper, {}) is None


def test_table_lists_each_operation_with_its_problem_kinds() -> None:
    result = table([_module()], {"Outer": Outer, "Single": Single})
    assert "| `vre_test.operation` | `First`, `Second`, `Third` |" in result
    assert "| `vre_test.other` | `First` |" in result
    assert "helper" not in result


def test_docs_page_is_up_to_date() -> None:
    assert DOCS_PAGE.read_text(encoding="utf-8") == current_table()
