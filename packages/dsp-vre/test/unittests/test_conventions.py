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


def _imports_create(path: Path) -> bool:
    return any(
        module == "dsp_vre._create" or module.startswith("dsp_vre._create.") for module in _imported_modules(path)
    )


def _may_import_create(path: Path) -> bool:
    relative = path.relative_to(PACKAGE)
    return relative.parts[0] == "_create" or relative.name == "operations.py"


def _nav_docs() -> list[Path]:
    developer_docs = [doc for doc in Path("docs/developers").rglob("*.md") if "adr" not in doc.parts]
    return [Path("docs/index.md"), *sorted(Path("docs/user").rglob("*.md")), *sorted(developer_docs)]


def test_only_the_operations_import_create() -> None:
    offenders = [
        str(path) for path in sorted(PACKAGE.rglob("*.py")) if not _may_import_create(path) and _imports_create(path)
    ]
    assert offenders == []


def test_no_deprecation_in_the_code_and_the_nav_docs() -> None:
    files = sorted(PACKAGE.rglob("*.py")) + _nav_docs()
    offenders = [str(file) for file in files if DEPRECATION.search(file.read_text(encoding="utf-8"))]
    assert offenders == []
