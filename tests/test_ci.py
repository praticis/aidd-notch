"""The versions of Python CI runs, that a failure on one of them holds a merge, and what the READMEs say of them."""
import re
import tomllib

import pytest
from doors import LANGS, ROOT, read

WORKFLOWS = ".github/workflows/"
# The check a merge requires. Without the `if`, GitHub skips it when a version fails, and a skipped check passes.
REQUIRED = """\
    if: ${{ always() }}
    needs: versions
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Every version passed
        env:
          RESULT: ${{ needs.versions.result }}
        run: test "$RESULT" = success
"""
# A job of that name, or one that takes it by its `name`, in the usual indentations and in flow style.
NAMED = r"""(?mx) ^(?:[ ]{2}|[ ]{4})["']?tests["']?\s*: | ^[ ]{4}["']?name["']?:\s*["']?tests["']?\s*(?:\#|$)
                 | [{,]\s*["']?name["']?:\s*["']?tests["']?\s*[,}]"""
VERSIONS = r"""    strategy:
      fail-fast: false
      matrix:
        python: \[("3\.\d+"(?:, "3\.\d+")*)\]
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
"""


def jobs(name):
    """Each job of a workflow, by its name, as text."""
    parts = re.split(r"(?m)^  ([\w-]+):\n", read(WORKFLOWS + name).split("\njobs:\n")[1])
    assert not parts[0].strip()
    return dict(zip(parts[1::2], parts[2::2]))


def versions():
    return re.match(VERSIONS, jobs("ci.yml")["versions"])[1].replace('"', "").split(", ")


def test_the_required_check_passes_only_when_every_version_did():
    assert list(jobs("ci.yml")) == ["tests", "versions"] and jobs("ci.yml")["tests"] == REQUIRED


def test_no_other_workflow_has_a_check_of_that_name():
    others = [path.name for path in (ROOT / WORKFLOWS).iterdir() if path.name != "ci.yml"]
    assert "commits.yml" in others
    assert not [name for name in others if re.search(NAMED, read(WORKFLOWS + name))]


def test_each_version_runs_the_tests_on_its_own_python():
    job = jobs("ci.yml")["versions"]
    assert re.findall(r"(?m)^\W*python-version: (.+)$", job) == ["${{ matrix.python }}"]
    assert job.count("actions/setup-python") == 1
    assert "      - name: Tests\n        run: |\n          pytest --junitxml=pytest-results.xml\n" in job
    assert "shell:" not in read(WORKFLOWS + "ci.yml")


def test_ci_skips_no_python_from_the_oldest_the_package_takes():
    runs = versions()
    assert runs == [f"3.{minor}" for minor in range(int(runs[0][2:]), int(runs[-1][2:]) + 1)]
    assert tomllib.loads(read("pyproject.toml"))["project"]["requires-python"] == f">={runs[0]}"
    commits = re.search(r'python-version: "(.+)"', read(WORKFLOWS + "commits.yml"))[1]
    container = re.search(r'"python:(.+)-slim"', read("notch"))[1]
    assert {commits, container} <= set(runs)


def test_no_job_waits_for_hours():
    for job in [*jobs("ci.yml").values(), *jobs("commits.yml").values()]:
        assert int(re.search(r"(?m)^    timeout-minutes: (\d+)$", job)[1]) <= 15


@pytest.mark.parametrize("page", ["README.md", *(f"README.{lang}.md" for lang in LANGS)])
def test_the_readme_names_the_versions_ci_runs(page):
    """All of them in one list, in order; a version named outside the list is one of them too."""
    listed = re.search(r"3\.\d+(?:\D{1,6}3\.\d+)+", read(page))[0]
    assert re.findall(r"3\.\d+", listed) == versions()
    assert set(re.findall(r"\b3\.\d+\b", read(page))) == set(versions())
