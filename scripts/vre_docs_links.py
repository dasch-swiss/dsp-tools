"""
Link each mention of a public dsp-vre name to its reference, with autorefs.

The script edits the pages of the dsp-vre docs and the docstrings of the modules that the docs render.
With `--check`, it changes nothing and exits with 1 if a file needs a link.
With `--sources`, it changes nothing and prints the modules that define the rendered names.

Usage, from the repository root:
    uv run python scripts/vre_docs_links.py [--check | --sources]
"""

import ast
import importlib
import pkgutil
import re
import sys
from dataclasses import dataclass
from pathlib import Path

LIMIT = 120
VRE = Path("packages/dsp-vre")

# a code span that is not a link: an optional `vre_*.` prefix, the name, an optional enum member,
# optional call arguments and optional chained calls. The arguments have no parentheses and no backticks:
# so the parts cannot overlap, and the regex cannot backtrack exponentially.
_SPAN = re.compile(r"(?<!\[)`((?:vre_\w+\.)?(\w+)(\.[A-Z_]+)?(?:\([^()`]*\))?(?:\.\w+\([^()`]*\))*)`(?!\])")
# a link to a public name: its target changes if the name moves to another module
_LINK = re.compile(r"\[`((?:vre_\w+\.)?(\w+)(?:[^\w`][^`]*)?)`\]\[([\w.]+)\]")
_SECTION = re.compile(r"(Args|Attributes|Returns|Raises):")
_ENTRY = re.compile(r"[\w*]+: ")


@dataclass(frozen=True)
class Names:
    """The public names and their link targets."""

    targets: dict[str, str]
    # public names that are also the names of parameters or fields: they link only as a call or with their module
    ambiguous: frozenset[str]


def link_text(text: str, names: Names, skip: str | None = None) -> str:
    """Link each code span in the text that names a public name, except `skip`, and update the target of each link."""

    def update(match: re.Match[str]) -> str:
        span, name = match.group(1), match.group(2)
        if name not in names.targets or name == skip:
            return match.group(0)
        return f"[`{span}`][{names.targets[name]}]"

    def replace(match: re.Match[str]) -> str:
        span, name = match.group(1), match.group(2)
        if name not in names.targets or name == skip:
            return match.group(0)
        if name in names.ambiguous and span == name:
            return match.group(0)
        return f"[`{span}`][{names.targets[name]}]"

    return _SPAN.sub(replace, _LINK.sub(update, text))


def wrap_line(line: str, continuation: int) -> list[str]:
    """Split a line that is too long at the last space outside a code span or a link."""
    parts = []
    while len(line) > LIMIT and (cut := _split_point(line)) and cut > continuation:
        parts.append(line[:cut].rstrip())
        line = " " * continuation + line[cut + 1 :].lstrip()
    return [*parts, line]


def _split_point(line: str) -> int | None:
    depth, in_code, point = 0, False, None
    for i, char in enumerate(line[: LIMIT + 1]):
        if char == "`":
            in_code = not in_code
        elif char == "[" and not in_code:
            depth += 1
        elif char == "]" and not in_code:
            depth -= 1
        elif char == " " and not in_code and depth == 0 and line[:i].strip():
            point = i
    return point


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _docstring_continuations(lines: list[str]) -> list[int]:
    result, section, header = [], None, 0
    for line in lines:
        stripped = line.strip()
        if _SECTION.fullmatch(stripped):
            section, header = stripped[:-1], _indent(line)
        elif section and stripped and _indent(line) <= header:
            section = None
        is_entry = section in ("Args", "Attributes", "Raises") and _indent(line) == header + 4
        if is_entry and _ENTRY.match(stripped):
            result.append(_indent(line) + 4)
        elif stripped.startswith("- "):
            result.append(_indent(line) + 2)
        else:
            result.append(_indent(line))
    return result


def _docstrings(tree: ast.Module) -> list[tuple[ast.Constant, str | None]]:
    """Each docstring and the name of its owner, so that the owner does not link to itself."""
    found: list[tuple[ast.Constant, str | None]] = []
    nodes: list[tuple[ast.AST, str | None]] = [(tree, None)]
    for node, owner in nodes:
        body = getattr(node, "body", [])
        for i, child in enumerate(body):
            if isinstance(child, ast.FunctionDef | ast.ClassDef):
                nodes.append((child, child.name))
            if (
                isinstance(child, ast.Expr)
                and isinstance(child.value, ast.Constant)
                and isinstance(child.value.value, str)
            ):
                previous = body[i - 1] if i else None
                name = previous.name.id if isinstance(previous, ast.TypeAlias) else owner
                found.append((child.value, name))
    return found


def link_docstrings(source: str, names: Names) -> str:
    """Link the public names in the docstrings of a module."""
    lines = source.split("\n")
    for node, owner in sorted(_docstrings(ast.parse(source)), key=lambda item: -item[0].lineno):
        start, end = node.lineno - 1, node.end_lineno or node.lineno
        block = [link_text(line, names, owner) for line in lines[start:end]]
        continuations = _docstring_continuations(block)
        lines[start:end] = [
            part for line, cont in zip(block, continuations, strict=True) for part in wrap_line(line, cont)
        ]
    return "\n".join(lines)


def link_page(text: str, names: Names) -> str:
    """Link the public names in the prose of a page. Headings, code blocks and `:::` directives stay."""
    result, in_fence, in_directive = [], False, False
    for line in text.split("\n"):
        if line.startswith("```"):
            in_fence = not in_fence
        if line.startswith(":::"):
            in_directive = True
        elif in_directive and line.strip() and not line.startswith(" "):
            in_directive = False
        if in_fence or in_directive or line.startswith(("#", "```", "{%")):
            result.append(line)
        elif line.startswith("|"):
            result.append(link_text(line, names))
        else:
            continuation = _indent(line) + 2 if line.lstrip().startswith("- ") else _indent(line)
            result.extend(wrap_line(link_text(line, names), continuation))
    return "\n".join(align_tables(result))


def align_tables(lines: list[str]) -> list[str]:
    """Pad the cells of each Markdown table to the width of their column."""
    result, i = list(lines), 0
    while i < len(result):
        if not result[i].startswith("|"):
            i += 1
            continue
        end = i
        while end < len(result) and result[end].startswith("|"):
            end += 1
        rows = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]] for line in result[i:end]]
        widths = [max(len(row[k]) for row in rows if set(row[k]) - {"-"}) for k in range(len(rows[0]))]
        result[i:end] = [_table_row(row, widths) for row in rows]
        i = end
    return result


def _table_row(row: list[str], widths: list[int]) -> str:
    cells = [
        "-" * width if not set(cell) - {"-"} else cell.ljust(width) for cell, width in zip(row, widths, strict=True)
    ]
    return "| " + " | ".join(cells) + " |"


def find_ambiguous(source_root: Path, public: set[str]) -> frozenset[str]:
    """The public names that are also the names of parameters or fields in the source."""
    local = set()
    for path in source_root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.arg):
                local.add(node.arg)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                local.add(node.target.id)
    return frozenset(public & local)


def load_names() -> Names:
    """Read the public names from the `__all__` of each `vre_*` module."""
    import dsp_vre  # noqa: PLC0415  # imported here, so that the tests run without the package

    exports = {
        info.name: importlib.import_module(f"dsp_vre.{info.name}").__all__
        for info in pkgutil.iter_modules(dsp_vre.__path__)
        if info.name.startswith("vre_")
    }
    targets = public_targets(exports)
    return Names(targets=targets, ambiguous=find_ambiguous(VRE / "src" / "dsp_vre", set(targets)))


def public_targets(exports: dict[str, list[str]]) -> dict[str, str]:
    """The link target of each public name: its path in the `vre_*` module that exports it."""
    return {name: f"dsp_vre.{module}.{name}" for module, names in exports.items() for name in names}


def source_module(init_source: str, name: str) -> str | None:
    """The module that defines a name, from the imports in the `__init__.py` of a `vre_*` module."""
    for node in ast.parse(init_source).body:
        if isinstance(node, ast.ImportFrom) and any(alias.name == name for alias in node.names):
            return node.module
    return None


def target_files() -> list[Path]:
    """The rendered modules and the pages of the user and developer docs, without the ADRs."""
    docs = VRE / "docs"
    pages = [docs / "index.md", *sorted((docs / "user").rglob("*.md"))]
    pages += sorted(path for path in (docs / "developers").rglob("*.md") if "adr" not in path.parts)
    directives = {
        m for page in docs.rglob("*.md") for m in re.findall(r"^::: dsp_vre\.(vre_\w+)\.(\w+)$", page.read_text(), re.M)
    }
    modules = set()
    for public, name in directives:
        module = source_module((VRE / "src" / "dsp_vre" / public / "__init__.py").read_text(), name)
        if module is None:
            raise ValueError(f"dsp_vre.{public} does not import {name}")
        modules.add(VRE / "src" / Path(*module.split(".")).with_suffix(".py"))
    return [*sorted(modules), *pages]


def main(argv: list[str]) -> int:
    if "--sources" in argv:
        print("\n".join(str(path) for path in target_files() if path.suffix == ".py"))
        return 0
    check = "--check" in argv
    names = load_names()
    changed = []
    for path in target_files():
        text = path.read_text()
        linked = link_docstrings(text, names) if path.suffix == ".py" else link_page(text, names)
        if linked != text:
            changed.append(path)
            if not check:
                path.write_text(linked)
    for path in changed:
        print(f"{'Missing links' if check else 'Linked'}: {path}")
    if check and changed:
        print("Run `just vre-docs-links` to add the links.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
