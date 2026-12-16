"""The conventions of CONVENTIONS.md that a test can check."""

import ast
import dataclasses
import inspect
from pathlib import Path
from types import ModuleType

import regex

from dsp_vre._models import contexts
from dsp_vre._models import problem_types
from dsp_vre._models import problems
from dsp_vre._models import results
from dsp_vre.vre_data_model import ClassName
from dsp_vre.vre_data_model import PropertyName
from dsp_vre.vre_results import ItemDone
from dsp_vre.vre_results import StepFinished
from dsp_vre.vre_results import StepStarted

PACKAGE = Path("src/dsp_vre")
DEPRECATION = regex.compile(r"deprecat", regex.IGNORECASE)
# the internal packages that implement the operations; the internal domain packages are not in it
ENGINE_PACKAGES = ("_create",)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    return imported | {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}


def _imports_engine_package(path: Path, package: str) -> bool:
    name = f"dsp_vre.{package}"
    return any(module == name or module.startswith(f"{name}.") for module in _imported_modules(path))


def _may_import(path: Path, package: str) -> bool:
    relative = path.relative_to(PACKAGE)
    return relative.parts[0] == package or relative.name == "operations.py"


def _dataclasses(module: ModuleType) -> list[type]:
    return [
        cls
        for _, cls in inspect.getmembers(module, inspect.isclass)
        if cls.__module__ == module.__name__ and dataclasses.is_dataclass(cls)
    ]


def _message_types() -> list[type]:
    progress_events = {StepStarted, ItemDone, StepFinished}
    modules = [contexts, problem_types, problems, results]
    found = [cls for module in modules for cls in _dataclasses(module) if cls not in progress_events]
    return [*found, ClassName, PropertyName]


def _nav_docs() -> list[Path]:
    developer_docs = [doc for doc in Path("docs/developers").rglob("*.md") if "adr" not in doc.parts]
    return [Path("docs/index.md"), *sorted(Path("docs/user").rglob("*.md")), *sorted(developer_docs)]


def test_the_engine_packages_exist() -> None:
    assert [package for package in ENGINE_PACKAGES if not (PACKAGE / package / "__init__.py").is_file()] == []


def test_only_the_operations_import_an_engine_package() -> None:
    offenders = [
        f"{path} imports {package}"
        for package in ENGINE_PACKAGES
        for path in sorted(PACKAGE.rglob("*.py"))
        if not _may_import(path, package) and _imports_engine_package(path, package)
    ]
    assert offenders == []


def test_no_deprecation_in_the_code_and_the_nav_docs() -> None:
    files = sorted(PACKAGE.rglob("*.py")) + _nav_docs()
    offenders = [str(file) for file in files if DEPRECATION.search(file.read_text(encoding="utf-8"))]
    assert offenders == []


def test_each_message_type_has_to_string_and_to_dict() -> None:
    offenders = [
        cls.__name__
        for cls in _message_types()
        if not (callable(getattr(cls, "to_string", None)) and callable(getattr(cls, "to_dict", None)))
    ]
    assert offenders == []


def test_the_message_types_include_the_results() -> None:
    assert {results.Success, results.PartialSuccess, results.Failure, results.SkippedItem} <= set(_message_types())
