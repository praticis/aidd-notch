"""The sweep of the labels' places: each place the generator puts a label in a project's pages, with each candidate of
a label's form in it, the slots filled as the generator fills them. A place goes to a child process of its own: the
renderer keeps memory at each drawing, and one process would not hold the whole sweep."""
import itertools
import multiprocessing
import resource
import time
from pathlib import Path

from aidd_notch.labels import LABELS, SLOT, SLOTS, refused
from aidd_notch.page_check import alone, check_page
from aidd_notch.pages import L, V, build
from aidd_notch.store import Roadmap

# One symbol of each class the form takes: a Latin letter, one of another script, a mark, a digit, a space, the ASCII
# punctuation it takes, and one that is not ASCII.
ALPHABET = ["a", "é", "ж", "́", "1", " ", ",", ".", ";", ":", "'", "(", ")", "?", "!", "-", "¿"]
# The common punctuation that is not ASCII, swept beside each symbol rather than in the alphabet, which would cost five
# times as much; and so the digits of other scripts, which the form takes as it takes `1`.
MARKS = ["¡", "¿", "«", "»", "—", "…", "“", "”"]
DIGITS = ["٣", "１"]
WORDS = ["www", "http", "mailto", "xmpp", "ftp", "https", "Done", "ok", "x", "item", "for", "ñandú", "über", "çà", "Ω",
         "日本", "a.b", "a-b", "a'b", "(a)", "a, b", "a: b", "a; b", "¿a?", "«a»", "a…"]
WORDS = list(dict.fromkeys(WORDS + [m + x for m in MARKS for x in ALPHABET + MARKS]
                           + [x + m for m in MARKS for x in ALPHABET + MARKS] + [f"a{m}a" for m in MARKS]
                           + [f"a {m} a" for m in MARKS]
                           + [d + x for d in DIGITS for x in ALPHABET + MARKS]
                           + [x + d for d in DIGITS for x in ALPHABET + MARKS]
                           + [f"a {d}. a" for d in DIGITS] + [f"a {d}) a" for d in DIGITS]))


def candidates() -> list[str]:
    texts = ("".join(combo) for n in (1, 2, 3) for combo in itertools.product(ALPHABET, repeat=n))
    return [text for text in itertools.chain(texts, WORDS) if refused("can_start", text) is None]


CANDIDATES = candidates()


def places(root) -> list[tuple]:
    """Each place of a label, in its top-level block, the values masked as `x`; the places of one masked line once."""
    out, seen = [], set()
    rm = Roadmap(Path(root))
    given = dict(rm.settings.labels)
    for path, parts in build(rm).items():
        masked = ["x" if isinstance(part, V) else part for part in parts]
        text, offsets, at = "".join(masked), [], 0
        for part in masked:
            offsets.append(at)
            at += len(part)
        for k, part in enumerate(parts):
            if not isinstance(part, L):
                continue
            start, end = offsets[k], offsets[k] + len(part)
            line = (text[text.rfind("\n", 0, start) + 1:start], part.key, text[end:text.find("\n", end)])
            if line in seen:
                continue
            seen.add(line)
            b0 = text.rfind("\n\n", 0, start)
            b1 = text.find("\n\n", end)
            out.append((path, text[0 if b0 < 0 else b0 + 2:start], (part.key, given.get(part.key, LABELS[part.key])), part.fills,
                        text[end:len(text) if b1 < 0 else b1 + 1],
                        [str(p) if isinstance(p, L) else p for p in parts], k))
    return out


def fill(text: str, fills: dict) -> str:
    return SLOT.sub(lambda m: str(fills[m.group(1)]), text)


def labels(key: str, template: str) -> list[str]:
    """The labels a place is swept with: each candidate in each piece between the slots, the others as the project
    gives them, and each slot at the start and at the end beside each symbol."""
    if not SLOTS[key]:
        return CANDIDATES
    pieces = SLOT.split(template)
    texts, slots = pieces[0::2], pieces[1::2]
    out = []
    for k in range(len(texts)):
        for candidate in CANDIDATES:
            new = texts[:k] + [candidate] + texts[k + 1:]
            out.append(new[0] + "".join(f"{{{slots[j]}}}" + new[j + 1] for j in range(len(slots))))
    for slot in SLOTS[key]:
        rest = " ".join(f"{{{other}}}" for other in SLOTS[key] if other != slot)
        for symbol in ALPHABET + MARKS:
            out += [f"{{{slot}}}{symbol}" + (f" {rest}" if rest else ""), (f"{rest} " if rest else "") + f"{symbol}{{{slot}}}"]
    return [label for label in out if refused(key, label) is None]


# What may reach past a label's own block, swept in its whole page: the words a link begins with, and the punctuation
# that is not ASCII, alone and around a letter.
RISK = ["http", "mailto", "xmpp", "a http", *MARKS, "¿a?", "«a»", "a…", "a — b", "“a”"]


def risky(key: str, template: str) -> list[str]:
    return [label for label in (word if not SLOTS[key] else f"{word} {template}" for word in RISK)
            if refused(key, label) is None]


def swept(place) -> tuple:
    """A place with each label, in its block; and, with the labels of risk, in its whole page."""
    path, before, (key, template), fills, after, parts, k = place
    broken, count = [], 0
    for label in labels(key, template):
        value = V(fill(label, fills), "notch.toml", {"label": key})
        count += 1
        if check_page(path, [before, value, after]) or alone(value) != (value.text, None):
            broken.append(label)
    for label in risky(key, template):
        count += 1
        if check_page(path, parts[:k] + [V(fill(label, fills), "notch.toml", {"label": key})] + parts[k + 1:]):
            broken.append(label)
    return key, count, broken[:3], len(broken), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def sweep(root) -> tuple[int, list, str]:
    """The calls made, the places that broke, and what it cost: the time, and the largest child's memory."""
    where, start = places(root), time.time()
    with multiprocessing.get_context("forkserver").Pool(4, maxtasksperchild=1) as pool:
        rows = pool.map(swept, where, chunksize=1)
    cost = f"{len(where)} places, {sum(r[1] for r in rows)} calls in {time.time() - start:.1f} s, largest child " \
           f"{max(r[4] for r in rows)} MiB"
    return sum(r[1] for r in rows), [r for r in rows if r[3]], cost
