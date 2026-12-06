import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(sys.platform != "linux", reason="current RSS requires Linux /proc/self/statm")
@pytest.mark.parametrize("load", ["page", "empty"])
def test_renderer_resident_memory_is_bounded(load):
    probe = Path(__file__).with_name("render_rss.py")
    result = subprocess.run([sys.executable, "-I", str(probe), load], capture_output=True, text=True)
    assert result.returncode == 0, (result.stdout, result.stderr)
