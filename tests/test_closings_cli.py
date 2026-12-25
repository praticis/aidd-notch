"""`closings` at the command line: its exits, which are those of `check`, what a person reads and what `--json` gives, the
range of a pull request's test merge, and the launcher, which hands the command on."""
import json
import shutil

from closings_repo import AFTER, close, closed, head, late, merge, on, put, repo  # noqa: F401
from conftest import EXAMPLE, ask, git, notch, script
from two import declare

from aidd_notch.cli import WAY
from aidd_notch.findings import Finding, say

JUDGED = "Judged: state/N7.toml.\n"


def test_the_command_exits_as_check_does(repo, capsys, tmp_path):
    """0 with nothing found, 1 with a finding, 2 when it could not judge, 3 on a failure no one foresaw."""
    assert ask(repo, capsys, "closings", "main..work") == (0, "The range writes no closing.\nNo finding.\n")
    close(repo)
    assert ask(repo, capsys, "closings", "main..work") == (0, JUDGED + "No finding.\n")
    sha = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert ask(repo, capsys, "closings", "main..work") == (
        1, JUDGED + f"1 finding(s):\n- {AFTER}{sha[:7]} changes 'src/a.py'\n{WAY}\n")
    assert ask(repo, capsys, "closings", "main..nowhere") == (
        2, "nothing is judged: 'nowhere' names no one commit in the root's git\n")
    done = script(repo, tmp_path, "closings", "main..work", boom="ops.judge")
    assert done.returncode == 3 and "an injected failure" in done.stderr and done.stdout == "", done
    for args, code in ((("closings", "main..work"), 1), (("closings", "main..work~1"), 0), (("closings", "main..nowhere"), 2)):
        done = script(repo, tmp_path, *args)
        assert done.returncode == code and bool(done.stderr) == (code == 2) and bool(done.stdout) == (code != 2), done


def test_a_closing_not_judged_is_said_with_why(repo, capsys):
    declare(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {"state/N8.toml": closed("0123456789abcdef0123456789abcdef01234567", repo="lib")}, "chore: close another")
    close(repo)
    assert ask(repo, capsys, "closings", "main..work") == (
        0, JUDGED + "Not judged, since each commit named is another repository's: state/N8.toml.\nNo finding.\n")


def test_json_says_what_the_text_says(repo, capsys):
    late(repo)
    named = put(repo, {"src/\u00e9.py": "e = 1\n"}, "fix: and another, under a name that is not ASCII")
    on(repo, "main", {"src/a.py": "a = 3\n"}, "feat: main moves")
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    code, out = ask(repo, capsys, "closings", "main..work")
    json_code, raw = ask(repo, capsys, "closings", "main..work", "--json")
    data = json.loads(raw)
    found = [Finding(**one) for one in data["findings"]]
    assert code == json_code == 1 and raw.isascii() and raw.count("\n") == 1
    assert data == {"format": 1, "judged": ["state/N7.toml"], "elsewhere": [], "findings": data["findings"]}
    assert [one.code for one in found] == ["work-after-closing", "work-after-closing", "merge-after-closing"]
    assert out.splitlines() == [JUDGED.strip(), "3 finding(s):", *(f"- {say(one)}" for one in found), WAY]
    assert out.isascii() and found[1].params == {"commit": named, "paths": ["src/\u00e9.py"]}
    assert found[2].file == "state/N7.toml" and found[2].place == {"closed": ""}
    assert found[2].params == {"commit": head(repo), "paths": ["src/a.py"]}
    assert ask(repo, capsys, "closings", "main..work~3", "--json") == (
        0, '{"format": 1, "judged": ["state/N7.toml"], "elsewhere": [], "findings": []}\n')
    assert ask(repo, capsys, "closings", "main..nowhere", "--json")[1].startswith("nothing is judged: ")


def test_the_range_of_a_test_merge_is_its_two_parents(repo, capsys):
    """CI checks out the merge of a pull request's head into its base: `HEAD^1` is the base's tip, `HEAD^2` the head."""
    sha = late(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "switch", "-q", "--detach", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge work into main", "work")
    code, out = ask(repo, capsys, "closings", "HEAD^1..HEAD^2")
    assert code == 1 and f"- {AFTER}{sha[:7]} changes 'src/a.py'" in out.splitlines(), out
    assert ask(repo, capsys, "closings", "HEAD^1..HEAD")[0] == 1 and ask(repo, capsys, "closings", "HEAD^2..HEAD^1")[0] == 0


def test_the_launcher_hands_the_command_on(repo):
    sha = late(repo)
    shutil.copy(EXAMPLE.parents[1] / "notch", repo / "notch")
    done = notch(repo, "closings", "main..work")
    assert done.returncode == 1 and f"- {AFTER}{sha[:7]} changes 'src/a.py'" in done.stdout.splitlines(), done
    assert notch(repo, "closings", "main..work~1").returncode == 0 and notch(repo, "closings", "main").returncode == 2
