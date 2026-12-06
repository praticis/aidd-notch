"""The installed renderer against its pinned reference and its public callers."""
import ast
import functools
import subprocess
import sys
import tomllib
from unittest.mock import Mock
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
    assert page_check.check_page("page.md", ["# ", V("First title", "roadmap/map.toml", {"key": "title"}), "\n"]) == []
    assert calls == 3


@pytest.mark.parametrize("blocked", ["cmarkgfm", "ctypes", "_ctypes", "cmark_node_free",
                                     "cmark_get_default_mem_allocator", "wheel-load-error", "tasklist", "wheel-path",
                                     "wheel-open-error", "null-allocator", "null-callback"])
def test_renderer_import_contract(project, blocked):
    prove(project, "B2", 3)
    status = subprocess.run([sys.executable, "-I", "-m", "aidd_notch", "--root", str(project), "status"],
                            check=True, capture_output=True, text=True)
    child = Path(__file__).with_name("render_import.py")
    result = subprocess.run([sys.executable, "-I", str(child), blocked, str(project)], capture_output=True, text=True)
    if blocked == "wheel-path":
        assert result.returncode == 0, result.stderr
    else:
        assert status.stdout.strip() and result.stdout.startswith(status.stdout)
        reason = "HTML allocator" if blocked.startswith("null-") else blocked
        assert result.returncode == 2 and reason in result.stderr and "Traceback" not in result.stderr, result.stderr
        assert "3" in state(project, "B2")["done"]


DYNAMIC_IMPORTS = {"importlib": "import_module", "builtins": "__import__"}


def dynamic_import_names(node):
    if isinstance(node, ast.Import):
        return {f"{a.asname or a.name}.{DYNAMIC_IMPORTS[a.name]}" for a in node.names if a.name in DYNAMIC_IMPORTS}
    if isinstance(node, ast.ImportFrom):
        return {a.asname or a.name for a in node.names if a.name == DYNAMIC_IMPORTS.get(node.module)}
    return set()


def literal_import_argument(call):
    name = next((kw.value for kw in call.keywords if kw.arg == "name"), None)
    arg = call.args[0] if call.args else name
    return arg.value if isinstance(arg, ast.Constant) else None


def renderer_imports(source):
    nodes = list(ast.walk(ast.parse(source)))
    calls = {"__import__", "import_module", "importlib.import_module", "builtins.__import__"}
    names = []
    for node in nodes:
        calls.update(dynamic_import_names(node))
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            names.append(node.module)
    for node in nodes:
        if isinstance(node, ast.Call) and ast.unparse(node.func) in calls:
            names.append(literal_import_argument(node))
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
    assert renderer_imports("from importlib import import_module as load; load(name='ctypes.util')") == ["ctypes.util"]
    assert renderer_imports("from builtins import __import__ as load; load('cmarkgfm')") == ["cmarkgfm"]
    assert renderer_imports("import builtins as b; b.__import__(name='ctypes')") == ["ctypes"]


def test_parser_and_renderer_receive_the_reference_options_and_extensions(monkeypatch):
    options = render.cmark.Options.CMARK_OPT_FOOTNOTES
    render.cmark.core_extensions_ensure_registered()
    expected = [render.cmark.find_syntax_extension(name) for name in EXTENSIONS]
    assert all(handle is not None for handle in expected)
    assert list(render.syntax) == expected
    binding = Mock(wraps=render.cmark)
    native = Mock(wraps=render.native)
    native.CMARK_NODE_NONE = render.native.CMARK_NODE_NONE
    monkeypatch.setattr(render, "cmark", binding)
    monkeypatch.setattr(render, "native", native)
    assert render.draw("hello") == "<p>hello</p>\n"
    binding.parser_new.assert_called_once_with(options)
    assert native.cmark_render_html.call_args.args[1] == options
    assert [call.args[1] for call in native.cmark_parser_attach_syntax_extension.call_args_list] == expected


@pytest.fixture
def native_calls(monkeypatch):
    from types import SimpleNamespace
    released = []
    lifetime = [0]

    class NewParser(Mock):
        def __call__(self, *args):
            lifetime[0] = len(released)
            return super().__call__(*args)

    def using(*pointer_indices, result=None):
        class NativeCall(Mock):
            def __call__(self, *args):
                for index in pointer_indices:
                    pointer = args[index]
                    assert pointer != 0, "used a NULL native pointer"
                    current = released[lifetime[0]:]
                    assert pointer not in [p for _, p in current], "used a released native pointer"
                    if pointer == 3:
                        assert ("parser", 1) not in current, "used the extension list after its parser"
                return super().__call__(*args)
        return NativeCall(return_value=result)

    binding = SimpleNamespace(parser_new=NewParser(return_value=1), parser_feed=using(0),
                              parser_finish=using(0, result=2), parser_get_syntax_extensions=using(0, result=3))
    native = SimpleNamespace(CMARK_NODE_NONE=0, cmark_node_get_type=using(0, result=1),
                             cmark_parser_free=lambda p: released.append(("parser", p)),
                             cmark_parser_attach_syntax_extension=using(0, 1, result=1),
                             cmark_render_html=using(0, 2, result=4))
    ffi = SimpleNamespace(NULL=0, cast=lambda _, p: p, string=using(0, result=b""))
    for name, obj in (("cmark", binding), ("native", native), ("ffi", ffi),
                      ("free_tree", lambda p: released.append(("tree", p))),
                      ("free_html", lambda p: released.append(("html", p)))):
        monkeypatch.setattr(render, name, obj)
    return released


PARSER = [("parser", 1)]
TREE = [("tree", 2)] + PARSER
HTML = [("html", 4)] + TREE


@pytest.mark.parametrize(("module", "fn", "result", "released"), [
    ("cmark", "parser_new", 0, []),
    ("native", "cmark_parser_attach_syntax_extension", 0, PARSER),
    ("cmark", "parser_feed", OSError("cannot feed"), PARSER),
    ("cmark", "parser_finish", 0, PARSER),
    ("native", "cmark_node_get_type", 0, TREE),
    ("cmark", "parser_get_syntax_extensions", 0, TREE),
    ("native", "cmark_render_html", 0, TREE),
    ("ffi", "string", MemoryError("copy failed"), HTML),
    ("ffi", "string", OverflowError("copy failed"), HTML),
    ("ffi", "string", RuntimeError("copy failed"), HTML),
    ("ffi", "string", SystemError("copy failed"), HTML),
    ("ffi", "string", render.ctypes.ArgumentError("copy failed"), HTML),
    ("ffi", "string", b"\xff", HTML),
])
def test_native_failure_releases_each_owned_pointer(native_calls, module, fn, result, released):
    call = getattr(getattr(render, module), fn)
    if isinstance(result, Exception):
        call.side_effect = result
    else:
        call.return_value = result
    with pytest.raises(render.Refused):
        render.draw("text")
    assert native_calls == released


def test_empty_html_is_allocated_and_released(native_calls):
    assert render.draw("") == ""
    assert native_calls == HTML


@pytest.mark.parametrize("fault", [0, OSError("native render failed")])
def test_native_failure_during_check_is_a_refusal(project, capsys, native_calls, fault):
    from aidd_notch import cli
    render.ffi.string.return_value = b"<p>title</p>\n"
    render.native.cmark_render_html.side_effect = [4, fault]
    assert cli.main(["--root", str(project), "check"]) == 2
    err = capsys.readouterr().err
    assert "cmark" in err and "Traceback" not in err
    assert native_calls == HTML + TREE


@pytest.mark.parametrize("allocator", [None, "null callback"])
def test_unusable_html_allocator_is_refused_before_parsing(allocator):
    wheel = Mock()
    mem = None if allocator is None else Mock(contents=Mock(free=None))
    wheel.cmark_get_default_mem_allocator.return_value = mem
    with pytest.raises(render.Refused, match="HTML allocator"):
        render.releases(render.ctypes, wheel)
    wheel.cmark_node_free.assert_not_called()


def test_release_abi_and_owner():
    wheel = Mock()
    ct = render.ctypes
    allocator = wheel.cmark_get_default_mem_allocator
    tree, free = render.releases(ct, wheel)
    assert tree is wheel.cmark_node_free
    assert tree.argtypes == [ct.c_void_p] and tree.restype is None
    assert allocator.argtypes == []
    layout = allocator.restype._type_
    assert isinstance(layout, type) and issubclass(layout, ct.Structure)
    width = ct.sizeof(ct.c_void_p)
    assert ct.sizeof(layout) == 3 * width
    assert [getattr(layout, name).offset for name in ("calloc", "realloc", "free")] == [0, width, 2 * width]
    release_type = dict(layout._fields_)["free"]
    assert release_type._restype_ is None and release_type._argtypes_ == (ct.c_void_p,)
    allocator.assert_called_once_with()
    assert free is allocator.return_value.contents.free


def test_programming_fault_is_not_refused(native_calls):
    render.ffi.string.side_effect = TypeError("unexpected fault")
    with pytest.raises(TypeError, match="unexpected fault"):
        render.draw("text")
    assert native_calls == [("html", 4), ("tree", 2), ("parser", 1)]


def challenged(project, mode, injection):
    probe = Path(__file__).with_name("render_import.py")
    source = injection + "\nimport runpy, sys\nsys.argv = sys.argv[1:]\nrunpy.run_path(sys.argv[0], run_name='__main__')"
    return subprocess.run([sys.executable, "-I", "-c", source, probe, mode, project], capture_output=True, text=True)


@pytest.mark.parametrize(("extra_call", "marker"), [
    ("sys.audit('ctypes.dlopen', '/second-library.so')", "second-library.so"),
    ("sys.audit('ctypes.dlopen', None)", "None"),
    ("sys.modules['ctypes.util'].find_library('cmark-gfm')", "cmark-gfm"),
])
def test_wheel_probe_detects_a_second_load(project, extra_call, marker):
    injection = f"""import sys
add = sys.addaudithook
def add_and_notice(callback):
    add(callback)
    {extra_call}
sys.addaudithook = add_and_notice
"""
    child = challenged(project, "wheel-path", injection)
    assert child.returncode == 1 and marker in child.stderr, "probe accepted a second library"


def test_direct_draw_probe_detects_silent_fallback(project):
    prove(project, "B2", 3)
    injection = """import builtins
original = builtins.__import__
def load(name, globals=None, locals=None, fromlist=(), level=0):
    mod = original(name, globals, locals, fromlist, level)
    if name == 'aidd_notch' and fromlist == ('cli', 'page_check', 'render'):
        mod.render.draw = lambda text: ''
    return mod
builtins.__import__ = load
"""
    child = challenged(project, "ctypes", injection)
    assert child.returncode == 1 and "draw must refuse an unavailable renderer" in child.stderr, (
        "probe accepted an invalid direct draw", child.stderr)
