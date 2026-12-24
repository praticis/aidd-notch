"""The links of a commit, followed inside the folder as the disk follows them: what the disk reads by a path, the commit
gives by it, and nothing where the disk opens no file. Nor does the tool read more on the disk by these links
than the system does, but through a chain of them longer than the system follows."""
import os
import sys

import pytest
from conftest import put
from two import committed

from aidd_notch import repos, store

# From `docs/`, where `deep` leads to `other/far`, so that a step up from it is not one back to `docs`.
TARGETS = ["v.md", "./v.md", ".//v.md", "../docs/v.md", ".././docs/./v.md", "deep/x.md", "./deep/./x.md", "deep/../v.md",
           "deep/../../docs/v.md", "deep/../far/x.md", "chain.md/", "deep/./", "../texts/v.md", "../texts/deep/x.md", "./../other/far/x.md",
           "chain.md", "v.md/", "v.md/.", "v.md/../v.md", "v.md/x", "/v.md", "../../docs/v.md", "gone.md",
           "gone/../v.md", "deep", "deep/", "deep/.", ".", "..", "../docs", "round.md", "é.md"]


def on_the_disk(path):
    try:
        with open(path, encoding="utf-8") as file:
            return file.read()
    except OSError:
        return None


def link(root, rel, target):
    (root / rel).symlink_to(target)
    return rel


@pytest.fixture
def linked(tmp_path):
    root = tmp_path / "shelf"
    for rel in ("docs/v.md", "docs/é.md", "other/v.md", "other/far/x.md"):
        put(root, rel, f"What {rel} says.\n")
    for rel, target in (("texts", "./docs"), ("docs/deep", "../other/far"), ("docs/chain.md", "./chained.md"),
                        ("docs/chained.md", "../texts/v.md"), ("docs/round.md", "./round.md")):
        link(root, rel, target)
    return root


@pytest.mark.parametrize("below", [False, True], ids=["", "below the top of its git"])
def test_a_link_leads_where_the_disk_says(linked, below):
    ways = [link(linked, f"docs/l{n}", target) for n, target in enumerate(TARGETS)]
    ways += [f"{way}/{rel}" for way in ways for rel in ("v.md", "x.md", "deep/x.md", "../v.md")]
    commit = f"shelf@{committed(linked.parent if below else linked)}"
    read = [on_the_disk(linked / way) for way in ways]
    assert dict(zip(ways, repos.blobs(linked, commit, ways))) == dict(zip(ways, read))
    assert {way: store.opened(linked, way)[0] for way in ways} == dict(zip(ways, read))
    alone = ways[:len(TARGETS)]
    assert {way: repos.blobs(linked, commit, [way])[0] for way in alone} == dict(zip(alone, read))
    assert len({text for text in read if text}) == 4 and None in read


@pytest.mark.parametrize("name", ["LITERAL", "GLOB", "NOGLOB", "ICASE"])
def test_the_user_s_own_pathspecs_change_no_answer(linked, monkeypatch, name):
    """A path is asked of git as a path, however the user has git take the ones they type."""
    put(linked, ".gitignore", "docs/new.md\n")
    commit = f"shelf@{committed(linked)}"
    monkeypatch.setenv(f"GIT_{name}_PATHSPECS", "1")
    assert repos.blobs(linked, commit, ["texts/v.md", "docs/V.md"]) == ["What docs/v.md says.\n", None]
    assert repos.ignored(linked, ".", "docs/new.md") and not repos.ignored(linked, ".", "docs/v.md")


@pytest.mark.skipif(sys.platform in ("darwin", "win32"), reason="a file's name there is a text")
def test_a_link_to_a_name_that_is_no_text_is_followed(linked):
    """A name in Latin-1, as an old archive leaves one: git keeps its bytes."""
    where = os.fsencode(linked / "docs")
    os.rename(os.path.join(where, b"v.md"), os.path.join(where, b"\xe9.md"))
    os.symlink(b"./\xe9.md", os.path.join(where, b"l.md"))
    assert repos.blobs(linked, f"shelf@{committed(linked)}", ["texts/l.md"]) == ["What docs/v.md says.\n"]


def test_an_argument_no_command_takes_has_no_answer(linked):
    """A link made by hand may hold a character that no path has."""
    commit = committed(linked)
    assert repos.git(linked, "ls-tree", commit, "--", "./a\0b") is None


@pytest.mark.skipif(sys.platform != "linux", reason="each system goes through a number of links of its own")
def test_a_chain_of_links_ends_where_the_disk_s_does(linked):
    ways = [link(linked, f"docs/n{n}.md", f"n{n - 1}.md" if n else "v.md") for n in range(42)]
    read = [on_the_disk(linked / way) for way in ways]
    assert repos.blobs(linked, f"shelf@{committed(linked)}", ways) == read and read[-2:] == [None] * 2 and read[39]


@pytest.mark.parametrize("target", ["{root}/docs/v.md", "../../shelf/docs/v.md", "../../out.md", "../../../../../../../.."])
def test_a_link_that_leaves_the_folder_leads_to_no_proof(linked, target):
    """Even where the disk reads it: another clone has the folder in another place, or by another name."""
    put(linked.parent, "out.md", "Outside.\n")
    way = link(linked, "docs/l.md", target.format(root=linked))
    assert repos.blobs(linked, f"shelf@{committed(linked.parent)}", [way, "docs/v.md"]) == [None, "What docs/v.md says.\n"]
    assert os.path.exists(linked / way)
