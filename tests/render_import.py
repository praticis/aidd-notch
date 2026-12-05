"""Install an import or symbol barrier before the project enters the interpreter."""
import sys
from pathlib import Path

blocked, project = sys.argv[1:]


class BlockModule:
    def find_spec(self, fullname, path, target=None):
        if fullname.split(".")[0] == blocked:
            raise ModuleNotFoundError(f"blocked {fullname}", name=fullname)
        return None


def observe(event, args):
    if event == "ctypes.dlsym" and args[1] == blocked:
        raise AttributeError(f"unavailable symbol {blocked}")
    if event == "ctypes.dlopen" and args[0] is not None:
        libraries.append(Path(args[0]).resolve())


libraries = []
sys.meta_path.insert(0, BlockModule())
sys.addaudithook(observe)

from aidd_notch import cli, page_check, render

if blocked == "wheel-path":
    binary = Path(render.cmark._cmark.__file__).resolve()
    assert libraries == [binary], (binary, libraries)
    sys.exit(0)


def unexpected_draw(text):
    raise AssertionError("drew despite an unavailable renderer")


page_check.draw = unexpected_draw
assert (render.cmark is None) == (blocked == "cmarkgfm")
assert cli.main(["--root", project, "status"]) == 0
assert cli.main(["--root", project, "step", "B2", "3", "--by", "agent", "--on", "2026-11-28"]) == 0
why = render.unready()
assert why and blocked in why, why
sys.exit(cli.main(["--root", project, "check"]))
