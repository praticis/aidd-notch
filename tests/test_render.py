"""The installed renderer against its pinned reference and its public callers."""
import ast
import functools
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from conftest import EXAMPLE, prove, state
from test_values import HIDES, SHOWS, TERMS, drawn, is_term, values

from aidd_notch import page_check, render
from aidd_notch.pages import V

ROOT = EXAMPLE.parents[1]
EXTENSIONS = ("table", "autolink", "tagfilter", "strikethrough", "tasklist")
EDGES = {
    "empty": "", "footnotes": "one[^1] and two[^2]\n\n[^1]: note\n[^2]: another",
    "table": "| a | b |\n|:-|--:|\n| 1 | 2 |\n", "tasklist": "- [x] ready\n- [ ] waiting\n",
    "autolink": "www.example.org", "strike": "~~old~~", "tagfilter": "<script>example</script>\n\n<xmp>sample</xmp>",
    "unicode": "café e\u0301 日本語 😀", "embedded-NUL": "before\0after", "large": "un mot déjà écrit 😀\n\n" * 50_000,
}


def compare(text, label):
    oracle = render.cmark.markdown_to_html_with_extensions(
        text, options=render.cmark.Options.CMARK_OPT_FOOTNOTES, extensions=EXTENSIONS)
    actual = render.draw(text)
    got, want = actual.encode("utf-8"), oracle.encode("utf-8")
    if got != want:
        offset = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
        pytest.fail(f"{label}: first differing byte {offset}: {got[offset:offset+30]!r}, expected {want[offset:offset+30]!r}")
    return actual


def test_pages_and_edge_cases_match_reference_bytes():
    for folder in (EXAMPLE / "pages", ROOT / "pages"):
        for path in sorted(folder.rglob("*.md")):
            compare(path.read_bytes().decode("utf-8"), path.relative_to(ROOT))
    for name, text in EDGES.items():
        compare(text, name)


def test_draws_of_replaced_values_match_reference_bytes(monkeypatch):
    @functools.cache
    def checked(text):
        return compare(text, f"{path}, value {k}, replacement {replacement!r}")
    monkeypatch.setattr(page_check, "draw", checked)
    for path, parts, k in values():
        extra = [text for text, _ in TERMS.values()] if is_term(parts[k]) else SHOWS.values()
        for replacement in (*HIDES.values(), *extra):
            drawn(path, parts, k, replacement)


def test_healthy_page_draw_count(monkeypatch):
    calls = 0
    def counted(text):
        nonlocal calls
        calls += 1
        return render.draw(text)
    monkeypatch.setattr(page_check, "draw", counted)
    assert page_check.check_page("page.md", ["# ", V("First title", "title"), "\n"]) == []
    assert calls == 3


@pytest.mark.parametrize("blocked", ["cmarkgfm", "ctypes", "_ctypes", "cmark_node_free",
                                     "cmark_get_default_mem_allocator", "wheel-path"])
def test_renderer_import_contract(project, blocked):
    prove(project, "B2", 3)
    child = Path(__file__).with_name("render_import.py")
    result = subprocess.run([sys.executable, "-I", str(child), blocked, str(project)], capture_output=True, text=True)
    if blocked == "wheel-path":
        assert result.returncode == 0, result.stderr
    else:
        assert result.returncode == 2 and blocked in result.stderr and "Traceback" not in result.stderr, result.stderr
        assert "3" in state(project, "B2")["done"]


def renderer_imports(source):
    tree = ast.parse(source)
    names = []
    dynamic = {"__import__", "import_module"}
    modules = {"importlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
            modules.update(alias.asname for alias in node.names if alias.name == "importlib" and alias.asname)
        if isinstance(node, ast.ImportFrom):
            names.append(node.module or "")
            if node.module == "importlib":
                dynamic.update(alias.asname or alias.name for alias in node.names if alias.name == "import_module")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
            fn = ast.unparse(node.func)
            if fn in dynamic or fn in {name + ".import_module" for name in modules}:
                names.append(node.args[0].value)
    return [n for n in names if isinstance(n, str) and n.split(".")[0] in {"cmarkgfm", "ctypes"}]


def test_only_render_imports_the_pinned_binding_and_ctypes():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert "cmarkgfm==2025.10.22" in project["project"]["dependencies"]
    assert version("cmarkgfm") == "2025.10.22"
    paths = [ROOT / "notch"]
    for directory in ("src", "tests", "examples", "tools"):
        paths.extend((ROOT / directory).rglob("*.py"))
    for path in paths:
        if path != ROOT / "src/aidd_notch/render.py":
            assert not renderer_imports(path.read_text(encoding="utf-8")), path
    assert renderer_imports("import ctypes as ct; from cmarkgfm import cmark") == ["ctypes", "cmarkgfm"]
    assert renderer_imports("from importlib import import_module as load; load('ctypes.util')") == ["ctypes.util"]
