---
name: doc-writing
description: "House writing style for FinanceDashboard. Use whenever you write or edit text a person will read: docs in docs/, READMEs, ADRs, PR titles and descriptions, issues, commit messages, docstrings, comments, error messages, and UI copy. Also use when asked to make writing clearer, shorter, or less AI-sounding."
---

# Doc writing

House rules: [`docs/WRITING.md`](../../../docs/WRITING.md). Read it before you write a doc or a PR description. It wins over everything below.

The base style is the Google developer documentation style guide:

- `references/google-style.md` holds the rules that change most paragraphs. Read it the first time in a session that you write a doc.
- `references/avoid-words.md` lists words to avoid. Check it when a word feels like filler.
- `references/INDEX.md` lists the full guide in `references/pages/`. Read one page when you need one detail.

## The rules agents break most

1. **Answer first.** The first sentence gives the result, the command or the decision.
2. **Name who does what.** Active voice and "you".
3. **Be specific, or cut it.** Every claim needs a number, a path, a command or a date.
4. **No time words.** Delete *currently*, *now*, *new*, *recently*, *soon*. Write a date.
5. **Formatting for structure only.** Bold for UI names and run-in labels; lists for three or more parallel items; no emoji.

## Where a doc goes

Check [`docs/README.md`](../../../docs/README.md) before you create a doc: an idea for later is a GitHub issue, a "never" goes in `.out-of-scope/`, a decision is an ADR in `docs/adr/`, and working notes go in `.scratch/`. Add every new doc to that index, and run `python docs/check_links.py` before you commit.
