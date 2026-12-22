"""The conventions of CONVENTIONS.md that a test can check."""

import ast
from pathlib import Path

import pytest
import regex

PACKAGE = Path("src/dsp_vre")
DEPRECATION = regex.compile(r"deprecat", regex.IGNORECASE)
# the internal packages that implement the operations; the internal domain packages are not in it
ENGINE_PACKAGES = ("_create",)
# the modules of the core that only the primitives use, because they send requests
REQUEST_MODULES = ("dsp_vre._core.http", "dsp_vre._core.refusals")


def _imported_modules(path: Path) -> set[str]:
    """`from a import b` gives `a` and `a.b`, because `b` can be a module."""
    imported = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
    return imported


def _imports(path: Path, module: str) -> bool:
    return any(x == module or x.startswith(f"{module}.") for x in _imported_modules(path))


def _imports_primitives(path: Path) -> bool:
    return any(x.startswith("dsp_vre.") and "primitives" in x.split(".") for x in _imported_modules(path))


def _is_primitive(relative: Path) -> bool:
    """A primitive is in the module `primitives.py` or in the package `primitives/` of a domain."""
    return "primitives" in relative.with_suffix("").parts


def _is_operation_or_primitive(relative: Path) -> bool:
    return relative.name == "operations.py" or _is_primitive(relative)


def _source_files() -> list[Path]:
    return sorted(PACKAGE.rglob("*.py"))


def _nav_docs() -> list[Path]:
    developer_docs = [doc for doc in Path("docs/developers").rglob("*.md") if "adr" not in doc.parts]
    return [Path("docs/index.md"), *sorted(Path("docs/user").rglob("*.md")), *sorted(developer_docs)]


def test_the_engine_packages_exist() -> None:
    assert [package for package in ENGINE_PACKAGES if not (PACKAGE / package / "__init__.py").is_file()] == []


def test_only_the_operations_and_primitives_import_an_engine_package() -> None:
    offenders = [
        f"{path} imports {package}"
        for package in ENGINE_PACKAGES
        for path in _source_files()
        if not _is_operation_or_primitive(relative := path.relative_to(PACKAGE))
        and relative.parts[0] != package
        and _imports(path, f"dsp_vre.{package}")
    ]
    assert offenders == []


def test_only_the_operations_import_the_primitives() -> None:
    offenders = [
        str(path)
        for path in _source_files()
        if not _is_operation_or_primitive(path.relative_to(PACKAGE)) and _imports_primitives(path)
    ]
    assert offenders == []


def test_only_the_primitives_and_the_login_send_requests() -> None:
    offenders = [
        f"{path} imports {module}"
        for module in REQUEST_MODULES
        for path in _source_files()
        if not _is_primitive(relative := path.relative_to(PACKAGE))
        and relative.parts[0] not in {"_core", "_session.py"}
        and _imports(path, module)
    ]
    assert offenders == []


@pytest.mark.parametrize(
    "line",
    [
        "import dsp_vre._project.primitives",
        "from dsp_vre._project import primitives",
        "from dsp_vre._project.primitives import read_project",
        "from dsp_vre._permissions.primitives import groups",
        "from dsp_vre._permissions.primitives.groups import create_group",
        "if TYPE_CHECKING:\n    from dsp_vre._project import primitives",
    ],
)
def test_each_form_of_an_import_of_a_primitive_is_found(tmp_path: Path, line: str) -> None:
    module = tmp_path / "module.py"
    module.write_text(line, encoding="utf-8")
    assert _imports_primitives(module)


def test_no_deprecation_in_the_code_and_the_nav_docs() -> None:
    files = _source_files() + _nav_docs()
    offenders = [str(file) for file in files if DEPRECATION.search(file.read_text(encoding="utf-8"))]
    assert offenders == []
