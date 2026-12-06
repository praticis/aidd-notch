import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest


@pytest.mark.parametrize("change", ["missing", "duplicate", "skipped", "failure", "error"])
def test_linux_rss_guard_rejects_incomplete_or_unsuccessful_workloads(tmp_path, change):
    suite = ET.Element("testsuite")
    prefix = "test_renderer_resident_memory_is_bounded"
    page = ET.SubElement(suite, "testcase", classname="tests.test_render_memory", name=f"{prefix}[page]")
    empty = ET.SubElement(suite, "testcase", classname="tests.test_render_memory", name=f"{prefix}[empty]")
    if change == "missing":
        suite.remove(empty)
    elif change == "duplicate":
        suite.append(ET.fromstring(ET.tostring(page)))
    else:
        ET.SubElement(empty, change)
    report = tmp_path / "report.xml"
    ET.ElementTree(suite).write(report)
    guard = Path(__file__).resolve().parents[1] / "tools" / "check_rss_report.py"
    result = subprocess.run([sys.executable, str(guard), str(report)], capture_output=True, text=True)
    assert result.returncode == 1
    assert "both Linux renderer RSS workloads must pass" in result.stderr


def test_linux_rss_guard_accepts_both_workloads_and_unrelated_skip(tmp_path):
    suite = ET.Element("testsuite")
    for load in ("page", "empty"):
        ET.SubElement(suite, "testcase", classname="tests.test_render_memory",
                      name=f"test_renderer_resident_memory_is_bounded[{load}]")
    other = ET.SubElement(suite, "testcase", classname="test_other", name="unrelated")
    ET.SubElement(other, "skipped")
    report = tmp_path / "report.xml"
    ET.ElementTree(suite).write(report)
    guard = Path(__file__).resolve().parents[1] / "tools" / "check_rss_report.py"
    result = subprocess.run([sys.executable, str(guard), str(report)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
