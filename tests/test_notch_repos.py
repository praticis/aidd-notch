"""The launcher `notch` before a card that is not of the root's repository alone, or an item with no card: it names no
commit, and says to give it, whatever the history says."""
import pytest
from conftest import git, notch, state, swap, written
from two import API, BESIDE, carded, committed, declare


def on_a_branch(root):
    """An item's branch, with the tip of `origin/main` in it."""
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "switch", "-q", "-c", "work")


def with_no_origin(root):
    git(root, "switch", "-q", "-c", "work")


def detached(root):
    git(root, "switch", "-q", "--detach")


@pytest.fixture
def beside(repo):
    declare(repo, BESIDE)
    committed(repo.parent / "lib", {"src/api.py": API})
    return repo


def done(root, repos, *proofs):
    """B2 with a card over the repositories given, a step for each proof, ticked and committed: the commit's hash."""
    carded(root, repos, *(([proof], []) for proof in proofs), name="B2")
    for n in range(1, len(proofs) + 1):
        answer = notch(root, "step", "B2", str(n))
        assert answer.returncode == 0, answer.stderr
    return committed(root)


@pytest.mark.parametrize("history", [on_a_branch, with_no_origin, detached], ids=lambda one: one.__name__)
def test_a_card_of_two_repositories_asks_for_its_commits(beside, history):
    history(beside)
    own = done(beside, ["shelf", "lib"], "src/books/api.py", "lib:src/api.py")
    kept = written(beside)
    answer = notch(beside, "close", "B2")
    assert answer.returncode == 2 and written(beside) == kept
    assert answer.stderr == "notch: B2's card names 2 repositories: give --commit, one for each\n"
    lib = git(beside.parent / "lib", "rev-parse", "HEAD").strip()
    answer = notch(beside, "close", "B2", "--commit", f"shelf@{own}", "--commit", f"lib@{lib}")
    assert answer.returncode == 0, answer.stderr
    assert state(beside, "B2")["closed"]["commits"] == [f"shelf@{own}", f"lib@{lib}"]


@pytest.mark.parametrize("history", [on_a_branch, with_no_origin, detached], ids=lambda one: one.__name__)
def test_a_card_of_another_repository_asks_for_its_commit(beside, history):
    """The last commit of the root's branch is no commit of it."""
    history(beside)
    done(beside, ["lib"], "lib:src/api.py")
    kept = written(beside)
    answer = notch(beside, "close", "B2")
    assert answer.returncode == 2 and written(beside) == kept
    assert answer.stderr == "notch: B2's card is of lib, not of the root's repository: give --commit\n"
    lib = git(beside.parent / "lib", "rev-parse", "HEAD").strip()
    assert notch(beside, "close", "B2", "--commit", f"lib@{lib}").returncode == 0


@pytest.mark.parametrize("history", [on_a_branch, with_no_origin, detached], ids=lambda one: one.__name__)
def test_an_item_with_no_card_asks_for_its_commit(repo, history):
    path = repo / "roadmap" / "base.toml"
    path.write_text(path.read_text(encoding="utf-8") + '\n[[item]]\nid = "B9"\ntitle = "A sign at the door"\n'
                    'done_when = ["the sign is up"]\nverified_by = "anyone"\ndepends_on = ["B1"]\n', encoding="utf-8")
    commit = committed(repo)
    history(repo)
    kept = written(repo)
    for flags in ((), ("--no-card",)):
        answer = notch(repo, "close", "B9", *flags)
        assert answer.returncode == 2 and written(repo) == kept
        assert answer.stderr == "notch: B9 has no card at HEAD: give --commit, and --no-card to close an item with none\n"
    answer = notch(repo, "close", "B9", "--no-card", "--commit", f"shelf@{commit}")
    assert answer.returncode == 0 and state(repo, "B9")["closed"]["no_card"] is True, answer.stderr


@pytest.mark.parametrize("repos", [["shelf", "shelf"], ["shelf", "lib", "shelf"]], ids=["alone", "beside another"])
def test_a_repository_the_card_names_twice_is_one(beside, repos):
    """As the tool, which asks a commit of each repository, takes it."""
    committed(beside)
    on_a_branch(beside)
    commit = done(beside, repos, "src/books/model.py", "src/books/api.py", "src/books/test_api.py")
    answer = notch(beside, "close", "B2")
    if "lib" in repos:
        assert answer.returncode == 2 and "B2's card names 2 repositories" in answer.stderr, answer.stderr
        return
    assert answer.returncode == 0, answer.stderr
    assert state(beside, "B2")["closed"]["commits"] == [f"shelf@{commit}"]


@pytest.mark.parametrize("repos", ['[["a"], ["b"]]', '[["shelf"], ["shelf"]]', '[["shelf"]]', "3", '["shelf", 1]'])
def test_repositories_out_of_form_are_refused_in_words(beside, repos):
    """What is no list of names is not counted, and stops the launcher in no way that no one foresaw."""
    committed(beside)
    on_a_branch(beside)
    done(beside, ["shelf"], "src/books/model.py", "src/books/api.py", "src/books/test_api.py")
    swap(beside, "cards/B2.toml", 'repos = ["shelf"]', f"repos = {repos}")
    git(beside, "commit", "-q", "-a", "-m", "a slip")
    kept = written(beside)
    answer = notch(beside, "close", "B2")
    assert answer.returncode == 2 and written(beside) == kept
    assert answer.stderr == "notch: B2's card is not in shape: run `check`\n", answer.stderr


def test_a_card_of_the_root_s_repository_closes_as_before(beside):
    """With another repository declared, and by the name `notch.toml` gives the root's."""
    committed(beside)
    on_a_branch(beside)
    commit = done(beside, ["shelf"], "src/books/model.py", "src/books/api.py", "src/books/test_api.py")
    answer = notch(beside, "close", "B2")
    assert answer.returncode == 0, answer.stderr
    assert state(beside, "B2")["closed"]["commits"] == [f"shelf@{commit}"]
