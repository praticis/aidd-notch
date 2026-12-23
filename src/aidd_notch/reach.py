"""Where a proof is: in the root's repository, or in the one its prefix names, which `notch.toml` declares and the card
names. It runs no git."""
from __future__ import annotations

from pathlib import PurePosixPath

from aidd_notch.findings import Finding
from aidd_notch.store import Roadmap


def split(proof: str) -> tuple[str | None, str]:
    """A proof's repository, none for the root's, and its path there."""
    repo, _, path = proof.rpartition(":")
    return repo or None, path


def rooted(repos: tuple) -> str | None:
    """The name of the root's repository, when it is declared."""
    return next((name for name, path in repos if path == "."), None)


def named(rm: Roadmap, card: dict, at: str, shut: bool) -> list[Finding]:
    """The repository of each proof, by the data alone, whether its step is ticked or not: each proof has one finding at
    most, and what is missing for the whole card is said once."""
    found: list[Finding] = []
    for n, step in enumerate(card["step"], 1):
        for proof in step["proof"]:
            if why := misplaced(rm, card, proof, shut):
                one = Finding(why[0], at, {"step": str(n)} if why[1] else {}, why[1])
                found += [] if one in found else [one]
    return found


def misplaced(rm: Roadmap, card: dict, proof: str, shut: bool) -> tuple[str, dict] | None:
    """Why a proof is not in the repository it says, as a code and its parameters; none when it is. A closed card's proof
    keeps the repository whose commit attests it, though another was declared inside that one since."""
    repos, root, (repo, path) = dict(rm.settings.repos), rooted(rm.settings.repos), split(proof)
    if repo is not None and repo not in repos:
        return "repo-undeclared", {"repo": repo}
    if not shut and (form := deeper(repos, "" if repo in (None, root) else repos[repo], path, card["repos"])):
        return "proof-repo-inner", {"proof": proof, "form": form}
    if repo is not None and repo == root:
        return "proof-repo-root", {"proof": proof}
    if repos and (own := repo or root) not in card["repos"]:
        return ("proof-repo-not-named", {"proof": proof, "repo": own}) if own else ("repo-root-undeclared", {})
    return None


def deeper(repos: dict, base: str, path: str, own: list[str]) -> str | None:
    """The form of a proof that is in the folder of another declared repository, inside its own's, whose commits do not
    hold it: that of the deepest, and of one the card names when a folder has two names. By the paths alone: a proof of a
    repository around the root that goes back into it takes a folder's name, which the data does not say."""
    way = str(PurePosixPath(base, path))
    inside = [(len(at), name in own, name) for name, at in repos.items()
              if len(at) > len(base) and way.startswith(f"{at}/")]
    if not inside:
        return None
    deep, _, name = max(inside)
    return f"{name}:{way[deep + 1:]}"
