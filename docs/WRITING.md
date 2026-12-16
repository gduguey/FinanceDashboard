# Writing docs

How to write docs, PR descriptions, commit messages and comments in this repo.
Agents follow it too, through the `doc-writing` skill.

The base is the [Google developer documentation style guide](https://developers.google.com/style);
its [highlights](https://developers.google.com/style/highlights) cover most of it.
The rules below win where the two disagree.

## Write for the reader

- **Answer first.** Put the result, the command or the decision in the first
  sentence, and the background after it.
- **One doc, one job.** A how-to gives steps; an explanation says how and why
  something works. Link from one to the other instead of mixing them. The four
  types are listed in [the docs index](README.md).
- **Write for someone smart who wasn't there.** Define the app's own terms the
  first time you use them, and use plain words. The reader may not be a
  software engineer.
- **Be specific.** Name the file, the command, the number or the date. "Backs up
  at 3:00 UTC, keeps 14" beats "regular backups with good retention".

## Sentences

- Use "you" and the active voice. Say who does what: "`db.backup` uploads the
  dump", not "the dump is uploaded".
- Use the present tense. Use *will* only for something that happens later.
- Use *must* for a requirement and *can* for an option. Avoid *should*: the
  reader can't tell whether it's required.
- Put the condition first: "To restore a backup, run …".
- Keep sentences short. Use a list for three or more parallel items.
- Use sentence case for headings.

## What makes a doc sound machine-written

Cut these when you draft, and when you review a draft an agent wrote:

- **Filler and hype:** *robust, seamless, comprehensive, leverage, powerful,
  crucial, delve, streamline*. Use a plain word, or nothing.
- **Throat-clearing:** "It's important to note that", "In this section we
  will", "In summary". Say the thing.
- **Stacked hedges:** "this could potentially help". If you're unsure, say
  what you checked and what you didn't.
- **Groups of three by reflex,** bold on every line, and bullets for what is
  really a paragraph.
- **Claims without evidence:** "much faster" needs a number.
- **Restating the code.** Say why, and what the code can't show: decisions,
  rejected options, units, time zones, gotchas.
- **Time words:** *currently, now, new, soon, recently*. Write a date instead:
  "Status: implemented 2026-12-16."
- **Emoji and decoration.**

## Repo conventions

- **Money:** give the currency (`USD 1,200.00`, or `$1,200` when only dollars
  are possible). A posting's amount is positive when money arrives in an
  account and negative when it leaves.
- **Dates and times:** ISO dates (`2026-12-16`). Server schedules are in UTC;
  say which zone whenever a doc shows a time.
- Put paths, commands, settings and table names in backticks. Refer to a
  secret by its variable name, never its value.
- Link to code by path, such as `src/db/backup.py`, instead of copying it into
  the doc.
- Use Mermaid for diagrams: GitHub renders it and it diffs as text.
- The repo is public: no IP addresses, emails, account ids or personal data.
- A new doc goes into [the docs index](README.md) in the same PR.
