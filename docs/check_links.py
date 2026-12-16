# ruff: noqa: INP001, T201  # a standalone CI script, not part of a package
"""Fail when a Markdown file in the repo links to a file or heading that does not exist.

Checks every tracked `*.md` file's relative links, and their `#anchors` when the target is
Markdown, using GitHub's heading slugs. Links to websites are not fetched.

    python docs/check_links.py
"""

from __future__ import annotations

import re
import subprocess  # noqa: S404  # runs `git ls-files` with fixed arguments
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^\s*(```|~~~)")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")


def prose_lines(path: Path) -> list[str]:
    """Strip code from a Markdown file.

    Returns
    -------
        The file's lines outside fenced code blocks, with inline code removed.
    """
    lines, fenced = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            lines.append(re.sub(r"`[^`]*`", "", line))
    return lines


def slug(text: str) -> str:
    """Slugify a heading the way GitHub does.

    Returns
    -------
        The anchor GitHub gives the heading.
    """
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("`", "")
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def anchors(path: Path) -> set[str]:
    """Collect a Markdown file's heading anchors.

    Returns
    -------
        Every anchor, with repeats numbered as GitHub numbers them.
    """
    seen: dict[str, int] = {}
    found = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = HEADING.match(line)
        if not match:
            continue
        base = slug(match.group(1))
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if count == 0 else f"{base}-{count}")
    return found


def main() -> int:
    """Check every tracked Markdown file and print each broken link.

    Returns
    -------
        1 if any link is broken, else 0.
    """
    files = subprocess.run(
        ["git", "ls-files", "*.md"],  # noqa: S607  # git is on PATH wherever this runs
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    broken = []
    for name in files:
        path = ROOT / name
        for line in prose_lines(path):
            for url in LINK.findall(line):
                parts = urlsplit(url)
                if parts.scheme or url.startswith("//"):
                    continue
                target = (path.parent / unquote(parts.path)).resolve() if parts.path else path
                if not target.exists():
                    broken.append(f"{name}: {url} (no such file)")
                elif parts.fragment and target.suffix == ".md" and parts.fragment not in anchors(target):
                    broken.append(f"{name}: {url} (no such heading)")
    for line in broken:
        print(line)
    print(f"{len(files)} Markdown files checked, {len(broken)} broken links.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
