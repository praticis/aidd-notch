"""The catalogue as the tests pin it: each code with its kind, and the codes each planted case of `planted.py` gives, in
order. A code is never reused for another meaning, and a client's CI may read it: a code renamed breaks it."""
SHAPE = ["unknown-key", "key-missing", "wrong-kind", "list-empty", "list-over-ceiling", "text-empty", "out-of-form",
         "no-calendar-day", "text-lines", "text-unseen", "text-over-ceiling", "file-missing", "not-toml", "item-twice",
         "card-named-otherwise", "tick-not-number", "tick-not-table", "state-not-read-back", "file-unreadable",
         "folder-unreadable", "family-twice", "folders-overlap", "label-unknown", "label-slots", "label-spaced",
         "repo-twice", "label-character", "label-spaces", "label-start", "label-www", "label-ignorable", "label-list",
         "repo-root-twice"]
RULE = ["two-ends", "no-end", "sketch-without-first-step", "unknown-verifier", "author-without-why", "left-still-item",
        "depends-on-left", "depends-on-no-item", "cycle", "card-of-no-item", "card-of-sketch", "started-before",
        "stale-card", "closed-with-open-step", "item-changed-after-closing", "step-moved", "step-changed",
        "step-changed-while-moved", "state-out-of-form", "state-without-card", "state-of-no-item", "tick-without-step",
        "tick-without-step-fits", "read-missing", "context-changed", "ticked-out-of-order", "proof-missing",
        "proof-without-term", "read-unreadable", "proof-unreadable", "label-missing", "repo-undeclared",
        "slice-unlisted", "closed-before", "closed-sketch", "closed-with-no-card", "closing-commits-no-card",
        "repo-root-undeclared", "proof-repo-root", "proof-repo-inner", "proof-repo-not-named", "proof-unreached",
        "closing-commits"]
PAGE = ["page-missing", "page-stale", "page-extra", "file-not-page", "pages-folder-unreadable",
        "pages-entry-unreadable", "path-link", "path-not-folder", "path-folder", "partial-in-the-way", "value-raw-html",
        "value-struck", "value-not-paragraph", "value-image", "value-link-title", "value-empty-link", "value-no-text",
        "value-unseen", "value-code-changed", "value-count", "value-changes-around", "page-differs", "page-holds-more"]
COMMIT = ["commit-elsewhere", "commit-many-repositories", "commit-no-git", "commit-ambiguous", "commit-not-commit",
          "commit-shallow", "commit-missing", "commit-unread", "commit-without-proof", "commit-without-term",
          "proof-ignored"]
RANGE = ["closing-commit-lost", "closing-written-over", "work-after-closing", "merge-after-closing"]
KINDS = {code: kind for kind, codes in (("shape", SHAPE), ("rule", RULE), ("page", PAGE), ("commit", COMMIT),
                                        ("range", RANGE)) for code in codes}

CODES = {
    "an unknown key": ["unknown-key", "key-missing"], "a key missing": ["key-missing"],
    "a key of another kind": ["wrong-kind"], "a list empty": ["list-empty"], "a list over its ceiling": ["list-over-ceiling"],
    "a text empty": ["text-empty"], "a text out of its form": ["out-of-form"], "a date off the calendar": ["no-calendar-day"],
    "a text of two lines": ["text-lines"], "a text with an invisible character": ["text-unseen"],
    "a text over its ceiling": ["text-over-ceiling"], "a family's file missing": ["file-missing"],
    "a file that is no TOML": ["not-toml"], "an item twice": ["item-twice"],
    "a card named for another item": ["card-named-otherwise"], "a tick that is no step number": ["tick-not-number"],
    "a tick that is no table": ["tick-not-table"],
    "both ends": ["two-ends"], "no end": ["no-end"], "a sketch with no first step": ["sketch-without-first-step"],
    "an unknown verifier": ["unknown-verifier"], "the author's why missing": ["author-without-why"],
    "an item that left": ["left-still-item"], "a dependency that left": ["depends-on-left"],
    "a dependency that is no item": ["depends-on-no-item"], "a cycle": ["cycle"], "a card of no item": ["card-of-no-item"],
    "a card of a sketch": ["card-of-sketch"], "a card started before its dependency closed": ["started-before"],
    "a stale card": ["stale-card"], "a closing on an open step": ["closed-with-open-step"],
    "an item changed after its closing": ["item-changed-after-closing"], "a step moved": ["step-moved", "step-moved"],
    "a step changed": ["step-changed"], "a state out of its form": ["state-out-of-form"],
    "a state with no card": ["state-without-card"], "a state of no item": ["state-of-no-item"],
    "a tick past the last step": ["tick-without-step"], "a file to read missing": ["read-missing"],
    "a file to read changed": ["context-changed"],
    "a step taken out under a tick that fits another": ["step-changed-while-moved", "tick-without-step-fits"],
    "a tick out of order": ["ticked-out-of-order"], "a proof missing": ["proof-missing", "proof-without-term"],
    "a proof without its term": ["proof-without-term"],
    "a page missing": ["page-missing"], "a page edited by hand": ["page-stale"], "a page no data generates": ["page-extra"],
    "a file that is no page": ["file-not-page"],
    "a page that links to itself": ["pages-entry-unreadable"],
    "raw HTML": ["value-raw-html"], "struck text": ["value-struck"], "a heading": ["value-not-paragraph"],
    "an image": ["value-image"], "a link's title": ["value-link-title"], "a link with no text": ["value-empty-link"],
    "no text": ["value-no-text"], "an invisible character drawn": ["value-unseen"],
    "a term with a backtick": ["value-code-changed"],
    "a value that changes what stands around it": ["value-changes-around"],
}
# reached by a direct call or by a closing, not by a case of `planted.py`
ELSEWHERE = ["state-not-read-back", "value-count", "page-differs", "page-holds-more", *COMMIT,
             # reached by `test_render_paths.py`
             "family-twice", "path-link", "path-not-folder", "path-folder", "partial-in-the-way",
             # reached by `test_notch_toml.py`
             "folders-overlap", "label-unknown", "label-slots", "label-spaced", "repo-twice", "label-missing",
             "repo-undeclared", "label-character", "label-spaces", "label-start", "label-www", "label-ignorable",
             "label-list",
             # reached by `test_slices.py`
             "slice-unlisted",
             # reached by `test_no_card.py`
             "closed-before", "closed-sketch", "closed-with-no-card", "closing-commits-no-card",
             # reached by `test_repositories.py`
             "repo-root-twice", "repo-root-undeclared", "proof-repo-root", "proof-repo-inner", "proof-repo-not-named",
             # reached by `test_reach.py`
             "proof-unreached",
             # reached by `test_repo_commits.py`
             "closing-commits",
             # reached by `test_closings.py`
             *RANGE]
