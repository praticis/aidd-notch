"""Current resident bytes after drawing a fixed input repeatedly in a fresh process."""
import hashlib
import os
import sys
from pathlib import Path

LIMIT = 8 * 1024 * 1024
FIXTURE = Path(__file__).parent / "fixtures" / "renderer-build.md"
PAGE_HASH = "d7b55120d999f504ba6c08b9531fa40bb19cbf505bc2598e6514d4dbd64ca148"


def resident():
    return int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")


def growth(load):
    from aidd_notch import render
    if load == "page":
        data = FIXTURE.read_bytes()
        assert hashlib.sha256(data).hexdigest() == PAGE_HASH
        text, count = data.decode("utf-8"), 2000
    elif load == "empty":
        text, count = "", 20000
    else:
        raise ValueError(load)
    for _ in range(50):
        render.draw(text)
    before = resident()
    for _ in range(count):
        render.draw(text)
    return resident() - before


if __name__ == "__main__":
    delta = growth(sys.argv[1])
    if len(sys.argv) == 3:
        import json
        from aidd_notch import render
        file = Path(render.__file__).resolve()
        print(json.dumps({"sample": int(sys.argv[2]), "pid": os.getpid(), "load": sys.argv[1], "bytes": delta,
                          "path": str(file), "hash": hashlib.sha256(file.read_bytes()).hexdigest()}), flush=True)
    else:
        print(delta, flush=True)
    if delta > LIMIT:
        sys.exit("current RSS growth exceeded bound")
