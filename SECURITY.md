# Security policy

## Supported versions

There is no release yet: only the latest commit of `main` is supported.

## Reporting a vulnerability

Report it privately, through GitHub's
[private vulnerability reporting](https://github.com/praticis/aidd-notch/security/advisories/new). Do not open a public
issue, discussion or pull request about it. If that form cannot be reached, open an issue that says only that you have a
security report to make, with no detail, and ask for a private way to send it.

Say what you ran, on which commit, what happened and what you expected. A minimal project that shows it helps most.

## What counts

The tool reads a project's files, writes only its state and its pages (with its lock and the temporary file of each
write), and runs nothing a card says ([Principles](AGENTS.md#principles)). It reads git, and never commits, pushes or
fetches by itself ([How to run and test](AGENTS.md#how-to-run-and-test)). A report is welcome when the tool:

- reads or writes outside the project's root, or writes through a link;
- runs something that a project's data names;
- lets a page show what its data does not say.

What is known to be wrong or missing today is listed in [Where we are](AGENTS.md#where-we-are). A report of one of those
is still welcome when it shows a worse effect than the list says.

## Response

Best effort: the project has one maintainer, and no fixed time to answer.
