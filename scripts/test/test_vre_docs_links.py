from pathlib import Path

import pytest

from scripts import vre_docs_links
from scripts.vre_docs_links import Names
from scripts.vre_docs_links import align_tables
from scripts.vre_docs_links import find_ambiguous
from scripts.vre_docs_links import link_docstrings
from scripts.vre_docs_links import link_page
from scripts.vre_docs_links import link_text
from scripts.vre_docs_links import public_targets
from scripts.vre_docs_links import source_module
from scripts.vre_docs_links import wrap_line

NAMES = Names(
    targets={
        "Failure": "pkg.results.Failure",
        "Visibility": "pkg.visibility.Visibility",
        "add_user": "pkg.operations.add_user",
        "label": "pkg.texts.label",
    },
    ambiguous=frozenset({"label"}),
)


class TestLinkText:
    def test_links_a_name(self) -> None:
        assert link_text("A `Failure`.", NAMES) == "A [`Failure`][pkg.results.Failure]."

    def test_links_a_call(self) -> None:
        assert link_text("`add_user(users=...)`", NAMES) == "[`add_user(users=...)`][pkg.operations.add_user]"

    def test_links_an_enum_member_to_the_enum(self) -> None:
        assert link_text("`Visibility.PUBLIC`", NAMES) == "[`Visibility.PUBLIC`][pkg.visibility.Visibility]"

    def test_links_a_name_with_its_module(self) -> None:
        assert link_text("`vre_texts.label`", NAMES) == "[`vre_texts.label`][pkg.texts.label]"

    def test_keeps_an_ambiguous_name_without_call_or_module(self) -> None:
        assert link_text("`label`", NAMES) == "`label`"

    def test_links_an_ambiguous_name_as_a_call(self) -> None:
        assert link_text("`label(en=...)`", NAMES) == "[`label(en=...)`][pkg.texts.label]"

    def test_keeps_a_link(self) -> None:
        text = "[`Failure`][pkg.results.Failure]"
        assert link_text(text, NAMES) == text

    def test_updates_the_target_of_a_link(self) -> None:
        assert link_text("[`Failure`][old.Failure]", NAMES) == "[`Failure`][pkg.results.Failure]"

    def test_updates_the_target_of_a_link_with_module_and_call(self) -> None:
        text = "[`vre_x.add_user(a)`][old.add_user]"
        assert link_text(text, NAMES) == "[`vre_x.add_user(a)`][pkg.operations.add_user]"

    def test_keeps_a_link_to_an_unknown_name(self) -> None:
        text = "[`Unknown`][old.Unknown]"
        assert link_text(text, NAMES) == text

    def test_keeps_an_unknown_name(self) -> None:
        assert link_text("`Unknown`", NAMES) == "`Unknown`"

    def test_keeps_an_attribute_path(self) -> None:
        assert link_text("`self.Failure`", NAMES) == "`self.Failure`"

    def test_links_a_chained_call(self) -> None:
        assert link_text('`add_user("a").cls("b")`', NAMES) == '[`add_user("a").cls("b")`][pkg.operations.add_user]'

    def test_ends_fast_on_many_chained_calls_without_a_closing_backtick(self) -> None:
        text = "`add_user(" + ").a(" * 40
        assert link_text(text, NAMES) == text

    def test_keeps_a_self_reference(self) -> None:
        assert link_text("`Failure`", NAMES, skip="Failure") == "`Failure`"


class TestWrapLine:
    def test_keeps_a_short_line(self) -> None:
        assert wrap_line("short", 0) == ["short"]

    def test_wraps_at_the_last_space_before_the_limit(self) -> None:
        line = "a " * 70
        result = wrap_line(line.rstrip(), 4)
        assert all(len(part) <= vre_docs_links.LIMIT for part in result)
        assert result[1].startswith("    a")

    def test_does_not_wrap_inside_a_link(self) -> None:
        link = "[`add_user`][pkg.operations.add_user]"
        line = "x" * 100 + " " + link
        assert wrap_line(line, 0) == ["x" * 100, link]


class TestLinkDocstrings:
    def test_links_only_the_docstrings(self) -> None:
        source = 'def f() -> str:\n    """Return a `Failure`."""\n    return "`Failure`"\n'
        expected = 'def f() -> str:\n    """Return a [`Failure`][pkg.results.Failure]."""\n    return "`Failure`"\n'
        assert link_docstrings(source, NAMES) == expected

    def test_skips_the_self_reference(self) -> None:
        source = 'class Failure:\n    """Several `Failure` objects."""\n'
        assert link_docstrings(source, NAMES) == source

    def test_wraps_an_entry_with_a_deeper_indent(self) -> None:
        source = (
            f'def f(x: int) -> None:\n    """\n    Do it.\n\n    Args:\n        x: {"word " * 22}`Failure`.\n    """\n'
        )
        lines = link_docstrings(source, NAMES).split("\n")
        assert lines[6].startswith("            ")
        assert all(len(line) <= vre_docs_links.LIMIT for line in lines)


class TestLinkPage:
    def test_skips_headings_code_blocks_and_directives(self) -> None:
        page = (
            "# `Failure`\n\n```python\n`Failure`\n```\n\n::: pkg.results\n    options:\n        members: [`Failure`]\n"
        )
        assert link_page(page, NAMES) == page

    def test_links_the_prose_after_a_directive(self) -> None:
        page = "::: pkg.results\n\nA `Failure`.\n"
        assert link_page(page, NAMES) == "::: pkg.results\n\nA [`Failure`][pkg.results.Failure].\n"

    def test_aligns_a_table(self) -> None:
        page = "| A | B |\n| - | - |\n| `Failure` | x |\n"
        result = link_page(page, NAMES).split("\n")
        assert len({len(line) for line in result[:3]}) == 1


def test_align_tables_keeps_other_lines() -> None:
    assert align_tables(["text", "| a | bb |", "| - | - |", "more"]) == ["text", "| a | bb |", "| - | -- |", "more"]


def test_public_targets() -> None:
    result = public_targets({"vre_texts": ["label", "Label"]})
    assert result == {"label": "dsp_vre.vre_texts.label", "Label": "dsp_vre.vre_texts.Label"}


class TestSourceModule:
    INIT = "from dsp_vre._texts import label\nfrom dsp_vre._models.texts import Label\n"

    def test_finds_the_module_of_a_name(self) -> None:
        assert source_module(self.INIT, "Label") == "dsp_vre._models.texts"

    def test_returns_none_for_an_unknown_name(self) -> None:
        assert source_module(self.INIT, "Comment") is None


def test_find_ambiguous(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("def f(label: str) -> None: ...\nclass C:\n    add_user: int\n")
    assert find_ambiguous(tmp_path, {"label", "add_user", "Failure"}) == frozenset({"label", "add_user"})


class TestMain:
    @pytest.fixture
    def page(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        page = tmp_path / "page.md"
        monkeypatch.setattr(vre_docs_links, "load_names", lambda: NAMES)
        monkeypatch.setattr(vre_docs_links, "target_files", lambda: [page])
        return page

    def test_check_fails_on_a_missing_link(self, page: Path, capsys: pytest.CaptureFixture[str]) -> None:
        page.write_text("A `Failure`.\n")
        assert vre_docs_links.main(["--check"]) == 1
        assert str(page) in capsys.readouterr().out
        assert page.read_text() == "A `Failure`.\n"

    def test_check_passes_on_linked_files(self, page: Path) -> None:
        page.write_text("A [`Failure`][pkg.results.Failure].\n")
        assert vre_docs_links.main(["--check"]) == 0

    def test_fix_writes_the_links(self, page: Path, capsys: pytest.CaptureFixture[str]) -> None:
        page.write_text("A `Failure`.\n")
        assert vre_docs_links.main([]) == 0
        assert page.read_text() == "A [`Failure`][pkg.results.Failure].\n"
        assert str(page) in capsys.readouterr().out

    def test_sources_prints_only_the_modules(
        self, page: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        module = page.with_suffix(".py")
        monkeypatch.setattr(vre_docs_links, "target_files", lambda: [module, page])
        assert vre_docs_links.main(["--sources"]) == 0
        assert capsys.readouterr().out == f"{module}\n"
