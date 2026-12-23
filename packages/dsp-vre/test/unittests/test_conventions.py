"""The conventions of CONVENTIONS.md that a test can check."""

import ast
from pathlib import Path

import pytest
import regex

PACKAGE = Path("src/dsp_vre")
DEPRECATION = regex.compile(r"deprecat", regex.IGNORECASE)
# the package that converts the input into requests
SERIALISATION = "_serialisation"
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


def test_only_the_operations_and_primitives_import_the_serialisation() -> None:
    assert (PACKAGE / SERIALISATION / "__init__.py").is_file()
    offenders = [
        str(path)
        for path in _source_files()
        if not _is_operation_or_primitive(relative := path.relative_to(PACKAGE))
        and relative.parts[0] != SERIALISATION
        and _imports(path, f"dsp_vre.{SERIALISATION}")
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


def _functions(path: Path) -> dict[str, ast.FunctionDef]:
    return {x.name: x for x in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(x, ast.FunctionDef)}


def _reachable_functions(path: Path, function: str) -> dict[str, ast.FunctionDef]:
    """The function and the functions of its module that it uses, directly or not."""
    functions, reached, to_visit = _functions(path), {}, [function]
    while to_visit:
        name = to_visit.pop()
        if name not in reached:
            reached[name] = functions[name]
            names = {x.id for x in ast.walk(functions[name]) if isinstance(x, ast.Name)}
            to_visit.extend(names & functions.keys())
    return reached


def _reachable_primitives(path: Path, function: str) -> set[str]:
    """
    The primitives that the function uses, directly or through other functions of its module.
    A module of primitives that is used in another way than `module.primitive` is in the result with its own name.
    """
    imports = [x for x in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(x, ast.ImportFrom)]
    from_primitives = {
        alias.asname or alias.name: f"{node.module}.{alias.name}"
        for node in imports
        for alias in node.names
        if "primitives" in f"{node.module}.{alias.name}".split(".")
    }
    modules = {
        x for x, source in from_primitives.items() if Path("src", *source.split(".")).with_suffix(".py").is_file()
    }
    found = set()
    for reached in _reachable_functions(path, function).values():
        attributes = {
            node.value: node.attr
            for node in ast.walk(reached)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in modules
        }
        names = {x for x in ast.walk(reached) if isinstance(x, ast.Name) and x.id in from_primitives}
        found |= set(attributes.values()) | {x.id for x in names - attributes.keys()}
    return found


def test_an_operation_that_validates_reaches_only_primitives_that_read() -> None:
    validating = [
        (path, name)
        for path in PACKAGE.rglob("operations.py")
        for name in _functions(path)
        if name.startswith("validate_")
    ]
    assert [name for _, name in validating] == ["validate_data_model"]
    for path, name in validating:
        reached = _reachable_primitives(path, name)
        assert reached == {"read_data_models", "read_visibilities", "read_controlled_vocabularies"}
        assert not any("operations" in x.split(".") for x in _imported_modules(path))
    # the search finds the writes of an operation that has them
    assert {"create_class", "add_cardinality", "add_visibility"} <= _reachable_primitives(
        PACKAGE / "_data_model/operations.py", "create_or_skip_data_model"
    )


def test_a_primitive_that_reads_sends_only_get_requests() -> None:
    methods, others = set(), set()
    for path in _source_files():
        if not _is_primitive(path.relative_to(PACKAGE)):
            continue
        for name in _functions(path):
            if not name.startswith("read_"):
                continue
            others |= _reachable_primitives(path, name)
            for function in _reachable_functions(path, name).values():
                methods |= {
                    (name, ast.unparse(x.args[1]))
                    for x in ast.walk(function)
                    if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == "call"
                }
    assert ("read_visibilities", "'GET'") in methods
    assert {method for _, method in methods} == {"'GET'"}
    assert {x for x in others if not x.startswith("read_")} <= {"project_or_read"}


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
