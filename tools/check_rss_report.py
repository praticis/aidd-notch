"""Require both Linux RSS workloads to run successfully in the pytest report."""
import sys
import xml.etree.ElementTree as ET


def main():
    cases = ET.parse(sys.argv[1]).findall(".//testcase")
    prefix = "test_renderer_resident_memory_is_bounded["
    required = {f"{prefix}{load}]" for load in ("page", "empty")}
    selected = [case for case in cases if case.get("classname") == "tests.test_render_memory"
                and case.get("name", "").startswith(prefix)]
    if (len(selected) != len(required)
            or {case.get("name") for case in selected} != required
            or any(case.find(tag) is not None for case in selected for tag in ("skipped", "failure", "error"))):
        sys.exit("both Linux renderer RSS workloads must pass")


if __name__ == "__main__":
    main()
