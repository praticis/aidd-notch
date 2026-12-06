"""GitHub-flavored Markdown drawn by the pinned cmarkgfm wheel."""
from __future__ import annotations

from aidd_notch.store import Refused

EXTENSIONS = ("table", "autolink", "tagfilter", "strikethrough", "tasklist")


def releases(ct, wheel):
    """The HTML belongs to the root node's allocator, including on Windows."""
    class Allocator(ct.Structure):
        _fields_ = [("calloc", ct.c_void_p), ("realloc", ct.c_void_p),
                    ("free", ct.CFUNCTYPE(None, ct.c_void_p))]

    tree_free = wheel.cmark_node_free
    tree_free.argtypes = [ct.c_void_p]
    tree_free.restype = None
    allocator = wheel.cmark_get_default_mem_allocator
    allocator.argtypes = []
    allocator.restype = ct.POINTER(Allocator)
    mem = allocator()
    if not mem or not mem.contents.free:
        raise Refused("cmark has no HTML allocator or release function")
    return tree_free, mem.contents.free


def extensions():
    cmark.core_extensions_ensure_registered()
    result = []
    for name in EXTENSIONS:
        extension = cmark.find_syntax_extension(name)
        if extension is None:
            raise Refused(f"cmark has no {name} extension")
        result.append(extension)
    return tuple(result)


_unavailable = None
try:
    from cmarkgfm import cmark
except (ImportError, OSError) as error:
    cmark = None
    if not isinstance(error, ModuleNotFoundError) or error.name != "cmarkgfm":
        _unavailable = f"could not import the cmarkgfm renderer: {error}"

if cmark is not None:
    try:
        import ctypes
        wheel = ctypes.CDLL(cmark._cmark.__file__)
        free_tree, free_html = releases(ctypes, wheel)
        syntax = extensions()
        ffi, native = cmark._cmark.ffi, cmark._cmark.lib
        options = cmark.Options.CMARK_OPT_FOOTNOTES
    except (ImportError, OSError, AttributeError, ValueError, Refused) as error:
        _unavailable = f"the cmarkgfm renderer is unavailable: {error}"


def unready() -> str | None:
    """Why a page cannot be drawn here; none when it can."""
    if cmark is None and _unavailable is None:
        return "the pages are checked with the `cmarkgfm` package, which is not installed here"
    return _unavailable


def address(pointer):
    return int(ffi.cast("uintptr_t", pointer))


def html(root, parser):
    if native.cmark_node_get_type(root) == native.CMARK_NODE_NONE:
        raise Refused("cmark returned an invalid document")
    attached = cmark.parser_get_syntax_extensions(parser)
    if attached == ffi.NULL:
        raise Refused("cmark returned no list of attached extensions")
    buffer = native.cmark_render_html(root, options, attached)
    if buffer == ffi.NULL:
        raise Refused("cmark returned no HTML buffer")
    try:
        return ffi.string(buffer).decode("utf-8")
    finally:
        free_html(address(buffer))


def document(text, parser):
    for extension in syntax:
        if not native.cmark_parser_attach_syntax_extension(parser, extension):
            raise Refused("cmark could not attach a Markdown extension")
    cmark.parser_feed(parser, text)
    root = cmark.parser_finish(parser)
    if root == ffi.NULL:
        raise Refused("cmark returned no document")
    try:
        return html(root, parser)
    finally:
        free_tree(address(root))


def draw(text: str) -> str:
    """Draw with the parser alive through rendering: it owns the list of extensions."""
    if why := unready():
        raise Refused(why)
    try:
        parser = cmark.parser_new(options)
        if parser == ffi.NULL:
            raise Refused("cmark could not create a parser")
        try:
            return document(text, parser)
        finally:
            native.cmark_parser_free(parser)
    except (OSError, ValueError, OverflowError, MemoryError, RuntimeError, SystemError, ctypes.ArgumentError) as error:
        raise Refused(f"cmark could not draw the page: {error}") from error
