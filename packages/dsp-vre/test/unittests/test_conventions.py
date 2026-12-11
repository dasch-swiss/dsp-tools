"""The conventions of CONVENTIONS.md that a test can check."""

import ast
from pathlib import Path

import regex

PACKAGE = Path("src/dsp_vre")
DEPRECATION = regex.compile(r"deprecat", regex.IGNORECASE)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    return imported | {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}


def _private_packages() -> list[str]:
    return sorted(d.name for d in PACKAGE.iterdir() if d.name.startswith("_") and (d / "__init__.py").is_file())


def _imports_private_package(path: Path, package: str) -> bool:
    name = f"dsp_vre.{package}"
    return any(module == name or module.startswith(f"{name}.") for module in _imported_modules(path))


def _may_import(path: Path, package: str) -> bool:
    relative = path.relative_to(PACKAGE)
    return relative.parts[0] == package or relative.name == "operations.py"


def _nav_docs() -> list[Path]:
    developer_docs = [doc for doc in Path("docs/developers").rglob("*.md") if "adr" not in doc.parts]
    return [Path("docs/index.md"), *sorted(Path("docs/user").rglob("*.md")), *sorted(developer_docs)]


def test_there_is_a_private_package() -> None:
    assert "_create" in _private_packages()


def test_only_the_operations_import_a_private_package() -> None:
    offenders = [
        f"{path} imports {package}"
        for package in _private_packages()
        for path in sorted(PACKAGE.rglob("*.py"))
        if not _may_import(path, package) and _imports_private_package(path, package)
    ]
    assert offenders == []


def test_no_deprecation_in_the_code_and_the_nav_docs() -> None:
    files = sorted(PACKAGE.rglob("*.py")) + _nav_docs()
    offenders = [str(file) for file in files if DEPRECATION.search(file.read_text(encoding="utf-8"))]
    assert offenders == []
