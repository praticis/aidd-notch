"""A finding as data: a stable code from a closed catalogue, the file it is in, its place in that file and its
parameters. Its sentence is made only here, at the edge, from the catalogue's model: letter for letter the sentence the
tool has always said, so that a person reads what they read before and a machine reads the data."""
from __future__ import annotations

from dataclasses import dataclass, field

# The words of a place, in the order a sentence writes them after the file. A key or an entry is no part of them: a
# sentence names a key in its own words.
WHERE = (("family", "family {}"), ("left", "left {}"), ("item", "{}"), ("step", "step {}"), ("read", "read"),
         ("tick", "done {}"), ("closed", "closed"), ("table", "[{}]"), ("repo", "repo {}"))
# How a list among the parameters is written in its sentence, when not with ", ".
JOINS = {"cycle": " → "}

# code: (kind, model of the sentence). A kind says what the finding does to the commands: `shape`, what reading the
# files finds, stops `check` before the rules and the pages and has the other commands exit 2; `rule`, what the rules
# find after, has `check` exit 1; `page`, what the pages' phase finds; `commit`, why `close` refuses a commit given, which
# `check` never gives; `range`, what `closings` finds of a range, which `check` never gives either. A code is never reused
# for another meaning.
CATALOGUE = {
    "unknown-key": ("shape", "{where}: unknown key `{key}`"),
    "key-missing": ("shape", "{where}: `{key}` is missing"),
    "wrong-kind": ("shape", "{where}: `{key}` is not of the expected kind ({kind})"),
    "list-empty": ("shape", "{where}: `{key}` is empty"),
    "list-over-ceiling": ("shape", "{where}: `{key}`: holds {count} entries, over {ceiling}"),
    "text-empty": ("shape", "{where}: `{key}` is empty"),
    "out-of-form": ("shape", "{where}: `{key}` does not have the form of {form}: {text!r}"),
    "no-calendar-day": ("shape", "{where}: `{key}` is no day of the calendar: {text!r}"),
    "text-lines": ("shape", "{where}: {label}: holds more than one line"),
    "text-unseen": ("shape", "{where}: {label}: holds a control or invisible character (U+{char})"),
    "text-over-ceiling": ("shape", "{where}: {label}: holds {count} characters, over {ceiling}"),
    "file-missing": ("shape", "{where}: the file does not exist"),
    "not-toml": ("shape", "{where}: is not valid TOML: {detail}"),
    "item-twice": ("shape", "{where} is an item twice (first in {first})"),
    "card-named-otherwise": ("shape", "{where}: the file is named {name} and the card says it is for item {item}"),
    "tick-not-number": ("shape", "{where}: done: `{key}` is not a step number"),
    "tick-not-table": ("shape", "{where}: is not a table"),
    "state-not-read-back": ("shape", "{where}: the text would not read back the same"),
    "file-unreadable": ("shape", "{where}: cannot be read as text: {detail}"),
    "folder-unreadable": ("shape", "{where}: the folder cannot be listed: {detail}"),
    "label-unknown": ("shape", "{where}: {label}: is no label of the catalogue"),
    "label-slots": ("shape", "{where}: {label}: holds the slots {slots}, each once and as `{{name}}`, and no other brace"),
    "label-spaced": ("shape", "{where}: {label}: has a space at an end"),
    "label-character": ("shape", "{where}: {label}: holds {char!r}, which a label does not take"),
    "label-spaces": ("shape", "{where}: {label}: holds two spaces together"),
    "label-start": ("shape", "{where}: {label}: starts with neither a letter, `(`, nor punctuation that is not ASCII"),
    "label-www": ("shape", "{where}: {label}: holds `www`, which a page may turn into a link"),
    "label-ignorable": ("shape", "{where}: {label}: holds a character a page does not show (U+{char})"),
    "label-list": ("shape", "{where}: {label}: opens with a number and `.` or `)`, which a page draws as a list"),
    "repo-root-twice": ("shape", "{where}: two repositories have the path `.`: only one is the root's"),
    "repo-twice": ("shape", "{where}: the repository {name} is declared twice"),
    "folders-overlap": ("shape", "{where}: `{key}` and `{other}` are one folder, or one is inside the other"),
    "family-twice": ("shape", "{where}: another family has the same `file`, and its page would be this one's"),
    "two-ends": ("rule", "{where}: has `done_when` and `sketch`: it is one or the other"),
    "no-end": ("rule", "{where}: has neither `done_when` nor `sketch`"),
    "sketch-without-first-step": ("rule", "{where}: `sketch` and `first_step` go together: a sketch says what is missing "
                                          "and the first step"),
    "unknown-verifier": ("rule", "{where}: `verified_by` is one of: {verifiers}"),
    "author-without-why": ("rule", "{where}: when the author verifies, `verified_why` says why"),
    "left-still-item": ("rule", "{where}: is listed as having left the roadmap and is still an item"),
    "depends-on-left": ("rule", "{where}: depends on {dep}, which left the roadmap"),
    "depends-on-no-item": ("rule", "{where}: depends on {dep}, which is no item"),
    "cycle": ("rule", "a cycle of dependencies: {cycle}"),
    "card-of-no-item": ("rule", "{where}: is the card of an item that does not exist"),
    "card-of-sketch": ("rule", "{where}: the item is a sketch: a card comes only after it has `done_when`"),
    "started-before": ("rule", "{where}: started before {dep} closed"),
    "stale-card": ("rule", "{where}: STALE CARD: item {item} changed since the card was written (mark {then}, now "
                           "{now}); reread the card against the item and update the mark"),
    "closed-with-open-step": ("rule", "{where}: closed with an open step"),
    "item-changed-after-closing": ("rule", "{where}: ITEM CHANGED AFTER CLOSING (mark {then}, now {now}); reread the "
                                           "closing against the item and record it with `close {item} --again`"),
    "step-moved": ("rule", "{where}: STEP MOVED: its tick fits step {fits} now; a ticked step keeps its place"),
    "step-changed": ("rule", "{where}: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step "
                             "taken out; tick it again with `{again}`, or put that step back"),
    "step-changed-while-moved": ("rule", "{where}: STEP CHANGED: it was edited after its tick, or it took the place of "
                                         "a ticked step taken out; first put back the steps out of place: `{again}` is "
                                         "refused while a tick fits another step"),
    "state-out-of-form": ("rule", "{where}: is not in the form the tool writes it in"),
    "state-without-card": ("rule", "{where}: is the state of an item with no card"),
    "state-of-no-item": ("rule", "{where}: is the state of an item that does not exist"),
    "tick-without-step": ("rule", "{where}: the card has no step {tick}"),
    "tick-without-step-fits": ("rule", "{where}: the card has no step {tick}; its tick fits step {fits} now"),
    "read-missing": ("rule", "{where}: tells to read {path}, which does not exist"),
    "context-changed": ("rule", "{where}: CONTEXT CHANGED: {path} changed since the card was written (mark {then}, now "
                                "{now}); reread the card against the new text and update the mark"),
    "ticked-out-of-order": ("rule", "{where} ticked before step {first}"),
    "proof-missing": ("rule", "{where}: the proof {path} does not exist"),
    "proof-without-term": ("rule", "{where}: no proof holds `{term}`"),
    "label-missing": ("rule", "{where}: {label}: missing for the language {language}: the pages draw the English, "
                              "{english!r}, until it is given"),
    "closed-before": ("rule", "{where}: closed before {dep}"),
    "closed-sketch": ("rule", "{where}: closes a sketch"),
    "closed-with-no-card": ("rule", "{where}: was closed with no card, and has one now: take out the card, or the state, "
                                    "which reopens it"),
    "closing-commits": ("rule", "{where}: has not one commit of each repository of the card ({repos}): give a "
                                "`--commit` for each"),
    "closing-commits-no-card": ("rule", "{where}: a closing with no card has one commit or, when `notch.toml` declares "
                                        "repositories, at most one of each of those"),
    "slice-unlisted": ("rule", "{where}: the slice {slice} is not one of the `slices` of `notch.toml`"),
    "repo-undeclared": ("rule", "{where}: names the repository {repo}, which `notch.toml` does not declare"),
    "repo-root-undeclared": ("rule", "{where}: gives a proof with no repository, and no `[[repo]]` of `notch.toml` has "
                                     "the path `.`: declare the root's"),
    "proof-unreached": ("rule", "{where}: the proof {proof} is not checked: the repository {repo} is not at {path}"),
    "proof-repo-root": ("rule", "{where}: the proof {proof} names the root's repository: give it with no prefix"),
    "proof-repo-inner": ("rule", "{where}: the proof {proof} is in the folder of another repository: write it {form}"),
    "proof-repo-not-named": ("rule", "{where}: the proof {proof} is in a repository that `repos` does not name ({repo})"),
    "read-unreadable": ("rule", "{where}: tells to read {path}, which cannot be read as text: {detail}"),
    "proof-unreadable": ("rule", "{where}: the proof {path} cannot be read: {detail}"),
    "page-missing": ("page", "{where}: MISSING PAGE: run `render`"),
    "page-stale": ("page", "{where}: STALE PAGE: it is not what the data generates (run `render`, or undo the edit made "
                           "by hand)"),
    "page-extra": ("page", "{where}: a page that no data generates"),
    "file-not-page": ("page", "{where}: is no page: `render` keeps it"),
    "pages-folder-unreadable": ("page", "{where}: the folder cannot be listed: {detail}"),
    "pages-entry-unreadable": ("page", "{where}: whether it is a file cannot be told: {detail}"),
    "path-link": ("page", "{where}: stands in the way of a write: a symbolic link, which a write does not go through"),
    "path-not-folder": ("page", "{where}: stands in the way of a write: a file where a folder should be"),
    "path-folder": ("page", "{where}: stands in the way of a write: a folder where a file should be"),
    "partial-in-the-way": ("page", "{where}: stands in the way of a write: a link or a folder where a write puts its "
                                   "partial copy"),
    "value-raw-html": ("page", "{where}: holds raw HTML or a comment, which the page hides"),
    "value-struck": ("page", "{where}: holds struck text, which the page shows as no longer holding"),
    "value-not-paragraph": ("page", "{where}: is not one paragraph of text: the page would draw it as something else (a "
                                    "list, a heading, a table, a block of code) or hide it"),
    "value-image": ("page", "{where}: holds an image, which the page shows in place of text"),
    "value-link-title": ("page", "{where}: holds a link's title, which the page shows only under the pointer"),
    "value-empty-link": ("page", "{where}: holds a link with no text to read"),
    "value-no-text": ("page", "{where}: shows no text"),
    "value-unseen": ("page", "{where}: draws a control or invisible character (U+{char})"),
    "value-code-changed": ("page", "{where}: is not drawn as code that holds the term as written: a backtick, or a space "
                                   "at its ends, changes it"),
    "value-count": ("page", "{where}: the page's skeleton does not show each value once"),
    "value-changes-around": ("page", "{where}: on the page the value does not appear as written: it changes what stands "
                                     "around it"),
    "page-differs": ("page", "{where}: the generator's text: on the page the value does not appear as written: it "
                             "changes what stands around it"),
    "page-holds-more": ("page", "{where}: the page holds more than the skeleton and the values"),
    "commit-elsewhere": ("commit", "{commit}: not this card's repository ({repos})"),
    "commit-many-repositories": ("commit", "{commit}: its repository cannot be reached: declare each repository of the "
                                           "card in `notch.toml`"),
    "commit-no-git": ("commit", "{commit}: its repository cannot be reached: git cannot be asked from {path}"),
    "commit-ambiguous": ("commit", "{commit}: more than one object, or a branch or a tag, takes this name: give the whole "
                                   "hash"),
    "commit-not-commit": ("commit", "{commit}: is a {object}, not a commit"),
    "commit-shallow": ("commit", "{commit}: its repository cannot be reached: this clone of it is shallow, and the "
                                 "commit may be older"),
    "commit-missing": ("commit", "{commit}: no such commit in its repository's git"),
    "proof-ignored": ("commit", "git ignores {path}: add it to its repository, or give the step another proof"),
    "commit-unread": ("commit", "{commit}: git found it and did not give each proof in it: in a partial clone, reach its "
                                "origin and try again"),
    "commit-without-proof": ("commit", "{commit}: does not hold {path}, the proof of step {step}"),
    "commit-without-term": ("commit", "{commit}: no proof of step {step} holds `{term}`"),
    # A name here is one a commit chose, not one the data's shape holds: it is said in ASCII, on its line.
    "closing-commit-lost": ("range", "{where}: names {commits!a}, which the range's head does not hold: lost to a rebase, "
                                     "an amend or a force-push, or short for more than one commit"),
    "closing-written-over": ("range", "{where}: was written over another closing, to name a commit of the range"),
    "work-after-closing": ("range", "{where}: after the commit it names, {commit:.7} changes {paths!a}"),
    "merge-after-closing": ("range", "{where}: after the commit it names, {commit:.7} is not the merge git makes "
                                     "alone, in {paths!a}"),
}


@dataclass(frozen=True)
class Finding:
    """What a finding is, as data: its code, its file (none for a cycle, which is in no one file), its place in the
    file, each value a text, and its parameters, values of JSON."""
    code: str
    file: str | None = None
    place: dict = field(default_factory=dict)
    params: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.code not in CATALOGUE:
            raise ValueError(f"no code {self.code!r} in the catalogue")

    @property
    def kind(self) -> str:
        return CATALOGUE[self.code][0]


def where(finding: Finding) -> str:
    """The file and the place of a finding, in the words its sentence begins with. A page's finding is in the page, at
    the place of a value, which it names by the value's own file, place and key."""
    place = finding.place
    words = [finding.file, place.get("source")] + [form.format(place[key]) for key, form in WHERE if key in place]
    if finding.kind == "page" and "key" in place:
        words.append(place["key"] + (f", {place['entry']}" if "entry" in place else ""))
    # A word that is missing goes; one that is empty, an `id = ""`, keeps its place, as it always has.
    return ": ".join(word for word in words if word is not None)


def say(finding: Finding) -> str:
    """The sentence of a finding, made from its code's model."""
    place = finding.place
    label = f"labels.{place['label']}" if "label" in place else None
    if "key" in place:
        label = f"`{place['key']}`" + (f", {place['entry']}" if "entry" in place else "")
    params = {key: JOINS.get(key, ", ").join(value) if isinstance(value, list) else value
              for key, value in finding.params.items()}
    fields = {key: value for key, value in place.items() if key != "label"}
    if "label" in place:
        # A model that names a key, said of a label, names it as its table does.
        fields.setdefault("key", label)
    return CATALOGUE[finding.code][1].format(**fields, **params, where=where(finding), label=label)
