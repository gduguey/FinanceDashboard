# ruff: noqa: INP001, T201  # a standalone CI script, not part of a package
"""Fail when a blocked word appears in the repo, a pull request, or its commits.

The repo is public, and some names must never appear in it. The words are not in
the repo: they come from the `BLOCKED_WORDS` environment variable, one per line or
comma-separated, which CI fills from the repository secret of the same name. Matching
ignores case and also finds a word joined to other words.

It reads:

- every tracked file;
- the pull request's title and body, from `PR_TITLE` and `PR_BODY`;
- the message, author and committer of each commit in `BASE_SHA..HEAD_SHA`.

Run it from the repo root: `BLOCKED_WORDS=... python3 .github/scripts/check_blocked_words.py`.
It prints where a word was found, never the word.
"""

from __future__ import annotations

import os
import re
import subprocess  # noqa: S404  # runs git with fixed arguments
import sys
from pathlib import Path

WORDS = [w for w in (part.strip().lower() for part in re.split(r"[,\n]", os.environ.get("BLOCKED_WORDS", ""))) if w]


def hits(text: str) -> list[int]:
    """Return the line numbers of `text` that contain a blocked word.

    Returns
    -------
    list[int]
        One-based line numbers, in order.
    """
    return [n for n, line in enumerate(text.lower().splitlines(), 1) if any(word in line for word in WORDS)]


def git(*args: str) -> str:
    """Run git and return its output.

    Returns
    -------
    str
        Standard output, decoded as UTF-8.
    """
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout  # noqa: S603, S607


def read(path: str) -> str:
    """Return a tracked file's text, skipping bytes that aren't UTF-8.

    Returns
    -------
    str
        The file's text, or nothing when it's missing.
    """
    try:
        return Path(path).read_bytes().decode("utf-8", "ignore")
    except OSError:
        return ""


def main() -> int:
    """Print every place a blocked word appears.

    Returns
    -------
    int
        The exit code: 1 when a blocked word was found or the list is empty, else 0.
    """
    if not WORDS:
        print("BLOCKED_WORDS is empty. In CI, add the repository secret BLOCKED_WORDS.")
        return 1
    found = [f"{path}:{n}" for path in git("ls-files", "-z").split("\0") if path for n in hits(read(path))]
    found += [name for name in ("PR_TITLE", "PR_BODY") if hits(os.environ.get(name, ""))]
    base, head = os.environ.get("BASE_SHA"), os.environ.get("HEAD_SHA")
    if base and head:
        for sha in git("rev-list", f"{base}..{head}").split():
            if hits(git("show", "-s", "--format=%an <%ae>%n%cn <%ce>%n%B", sha)):
                found.append(f"commit {sha[:7]} (message, author or committer)")
    for place in found:
        print(f"Blocked word in {place}")
    print(f"{len(found)} place(s) with a blocked word, checking {len(WORDS)} word(s).")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
