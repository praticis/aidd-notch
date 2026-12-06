"""Install an import or symbol barrier before the project enters the interpreter."""
import importlib
import sys
from pathlib import Path
from unittest.mock import Mock, patch

blocked, project = sys.argv[1:]


class BlockModule:
    def find_spec(self, fullname, path, target=None):
        if fullname == "cmarkgfm" and blocked == "wheel-load-error":
            raise OSError("wheel-load-error: incompatible architecture")
        if fullname.split(".")[0] == blocked:
            raise ModuleNotFoundError(f"blocked {fullname}", name=fullname)
        return None


def observe(event, args):
    if event == "ctypes.dlsym" and args[1] == blocked:
        raise AttributeError(f"unavailable symbol {blocked}")
    if event == "ctypes.dlopen" and blocked == "wheel-path":
        libraries.append(Path(args[0]).resolve() if args[0] is not None else None)


def unexpected_draw(*args):
    raise AssertionError("drew despite an unavailable renderer")


libraries = []
if blocked == "wheel-path":
    # Constructing ctypes.pythonapi can open the process handle during ctypes initialization.
    search = patch("ctypes.util.find_library", return_value=None).start()
if blocked in {"wheel-open-error", "null-allocator", "null-callback"}:
    parser = patch("cmarkgfm.cmark.parser_new", side_effect=unexpected_draw).start()
    fallback = patch("cmarkgfm.cmark.markdown_to_html_with_extensions", side_effect=unexpected_draw).start()
    wheel = Mock()
    wheel.cmark_get_default_mem_allocator.return_value = None if blocked == "null-allocator" else Mock(contents=Mock(free=None))
    error = OSError(blocked) if blocked == "wheel-open-error" else None
    load = patch("ctypes.CDLL", return_value=wheel, side_effect=error).start()
sys.meta_path.insert(0, BlockModule())
sys.addaudithook(observe)

from aidd_notch import cli, page_check, render

if blocked == "wheel-path":
    binary = Path(render.cmark._cmark.__file__).resolve()
    search.assert_not_called()
    assert libraries == [binary], (binary, libraries)
    sys.exit(0)

if blocked == "tasklist":
    lookup = render.cmark.find_syntax_extension
    render.cmark.find_syntax_extension = lambda name: None if name == blocked else lookup(name)
    importlib.reload(render)

if render.cmark is not None:
    render.cmark.markdown_to_html_with_extensions = unexpected_draw
    render.cmark.parser_new = unexpected_draw
page_check.draw = unexpected_draw
assert (render.cmark is None) == (blocked in {"cmarkgfm", "wheel-load-error"})
assert cli.main(["--root", project, "status"]) == 0
assert cli.main(["--root", project, "step", "B2", "3", "--by", "agent", "--on", "2026-11-28"]) == 0
why = render.unready()
reason = "HTML allocator" if blocked.startswith("null-") else blocked
assert why and reason in why, why
if blocked == "cmarkgfm":
    assert "not installed here" in why, why
try:
    render.draw("direct call")
except cli.ops.Refused as refusal:
    assert str(refusal) == why
else:
    raise AssertionError("draw must refuse an unavailable renderer")
code = cli.main(["--root", project, "check"])
if blocked in {"wheel-open-error", "null-allocator", "null-callback"}:
    load.assert_called_once_with(render.cmark._cmark.__file__)
    parser.assert_not_called()
    fallback.assert_not_called()
    wheel.cmark_node_free.assert_not_called()
sys.exit(code)
