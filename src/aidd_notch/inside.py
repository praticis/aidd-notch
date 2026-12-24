"""Where a path of the project resolves, and whether that is inside its root: by name, or as the disk knows the root by
another name, in another case on a disk that ignores it, by a bind mount or a firmlink. Only `lstat` and `readlink`,
never an open: what lies outside is not read."""

import errno
import itertools
import os
import stat
from pathlib import Path

# What a read says of a path that resolves outside the project's root, or into git's own folder: neither is the
# project's, and nothing of either is read, as its text, its mark or even its name would answer what lies there.
OUTSIDE, GITS = "it resolves outside the project's root", "it resolves into git's own folder"
# In place of Python's own reason, which counts the letters of the path as it resolves, any outside among them.
UNWRITTEN = "the locale's encoding cannot write its name"


def placed(base_at: Path, rel: str) -> tuple[str, ...] | str:
    """The parts below the base of where a path of it resolves, every link followed, or why it is not read: the reason
    of the first step on its way that is not the project's, wherever it ends. `realpath` is taken at its word only for
    a path with no link on its way: past a loop, or a file in some versions of Python, it drops a `..` by its text, and
    it may leave a link in what it gives."""
    try:
        end, why = Path(os.path.realpath(base_at / rel, strict=True)), None
    except (OSError, UnicodeError, RecursionError):
        end = None
    if end != base_at / rel:
        end, why = followed(base_at, rel)
    parts = under(base_at, end) if end else None
    if parts is None or any(map(git_s, parts)):
        return why or followed(base_at, rel)[1] or (OUTSIDE if parts is None else GITS)
    return parts


def followed(base_at: Path, rel: str) -> tuple[Path | None, str | None]:
    """Where a path ends, its links followed one at a time, or none when they never end or one cannot be read; and the
    reason of its first step that is not the project's, so that what lies past it does not change the answer, or else
    the system's word for what stopped it. A link is walked once, and only where each ends is kept. A step up from what
    is no folder, or a link that asks a folder there by the `/` it ends in, before any step out of the project, is an
    error at the end: the system opens nothing by it. A path through more than 40 links is still followed to its end,
    past where Linux and a commit's reader stop: a closing refuses such a proof."""
    at, ahead, ends, why, lost = str(base_at), [*reversed(Path(rel).parts)], {}, None, None
    names, above = [at], set()
    while ahead:
        part = ahead.pop()
        if isinstance(part, tuple):
            ends[part[0]] = at
            continue
        # `pathlib` keeps a `//` that a name begins with, which the system reads as `/`.
        here = at if part == "." else (
            os.path.dirname(at) if part == ".." else os.path.join(at, "/" if part == "//" else part))
        lost = lost or (no_folder(at) if part in (".", "..") and not why else None)
        why = why or strayed(base_at, names, above, here)
        if here in ends:
            if ends[here] is None:
                return None, why or os.strerror(errno.ELOOP)
            at = ends[here]
            continue
        try:
            target = None if part in (".", "..") else pointed(here)
        except UnicodeError:
            return None, why or UNWRITTEN
        except OSError as error:
            return None, why or error.strerror or str(error)
        if target is None:
            at = here
        else:
            ends[here] = None
            ahead += [(here,), *reversed(told(target))]
    if lost and not why:
        raise OSError(lost, os.strerror(lost))
    return None if lost else Path(at), why


def told(target: str) -> tuple[str, ...]:
    """The parts of what a link says: `pathlib` drops a `/` or a `/.` at its end, which asks that a folder be there."""
    return (*Path(target).parts, *(["."] if target.endswith(("/", "/.")) else []))


def no_folder(path: str) -> int | None:
    """The system's error for a step up from a path, every link of it followed, that is no folder; none for a folder."""
    try:
        return None if stat.S_ISDIR(os.lstat(path).st_mode) else errno.ENOTDIR
    except OSError as why:
        return why.errno


def pointed(path: str) -> str | None:
    """What a link says, or a junction on Windows; none for what is not one, or is not there. A link that cannot be read
    is an error, and so is a path longer than the system takes, or one the locale's encoding has no letters for:
    nothing past it opens."""
    try:
        return os.readlink(path)
    except UnicodeError:
        raise
    except (OSError, ValueError) as why:
        code = getattr(why, "errno", None)
        if code not in (errno.EINVAL, errno.ENOENT) and (code == errno.ENAMETOOLONG or os.path.islink(path)):
            raise
        return None


def strayed(base_at: Path, names: list[str], above: set[str], step: str) -> str | None:
    """Why a step of a way is not the project's, when each one before it is; none for a folder above the base, which an
    absolute link names. `names` holds the base's own name, and takes each other one the way goes by; `above` takes the
    folders above it, so that the disk is asked of each once."""
    if step in above:
        return None
    for name in names:
        if step == name:
            return None
        if step.startswith(os.path.join(name, "")):
            return GITS if git_s(os.path.basename(step)) else None
    if the_base(base_at, step):
        names.append(step)
        return None
    if any(one_folder(up, step) for up in base_at.parents):
        above.add(step)
        return None
    return OUTSIDE


def git_s(name: str) -> bool:
    """Whether a name is one of git's own folder: in any case of letters, with dots or spaces after it, or the short
    name an NTFS disk also gives it."""
    return name.casefold().rstrip(". ") in (".git", "git~1")


def under(base_at: Path, where: Path) -> tuple[str, ...] | None:
    """The parts of a resolved path below the base, or none when it is not below it: by name, or else by the disk's
    identity of the path or of one of its folders, when the same parts under the base's own name are the same at each
    level, as they are not below a mount only the other name has."""
    top = len(base_at.parts)
    if Path(*where.parts[:top]) == base_at:
        return where.parts[top:]
    for up in itertools.chain((where,), where.parents):
        if the_base(base_at, up):
            parts = where.relative_to(up).parts
            return parts if alike(where, base_at.joinpath(*parts), len(parts)) else None
    return None


def the_base(base_at: Path, path: Path | str) -> bool:
    """Whether the disk knows a path as the base. A disk that gives the base the identity of its parent is not asked:
    any two folders would then be one."""
    return one_folder(base_at, path) and not one_folder(base_at, base_at.parent)


def one_folder(one: Path, other: Path | str) -> bool:
    """Whether the disk gives two paths one identity; a number 0, as a disk with none to give says, is no identity."""
    mark = known(one)
    return mark is not None and mark[1] != 0 and mark == known(other)


def alike(one: Path, other: Path, levels: int) -> bool:
    """Whether two paths, so many levels below one folder, are the same at each: one identity, or none for either. The end
    alone does not say it: a mount only one of them has may hold a file that a link in the other reaches outside, and a
    name missing there would answer for what it holds. A loop, not a call of itself: a path may be deeper than the
    interpreter lets a function call itself."""
    for _ in range(levels):
        if known(one) != known(other):
            return False
        one, other = one.parent, other.parent
    return True


def known(path: Path | str) -> tuple[int, int] | None:
    """The disk's identity of what is at a path, itself when it is a link; none where the disk gives none."""
    try:
        mark = os.lstat(path)
    except (OSError, UnicodeError):
        return None
    return mark.st_dev, mark.st_ino
