# ruff: noqa: INP001  # a standalone build script, not part of a package
"""Build the FinanceDashboard handbook: the Markdown in docs/ as a styled site, plus a pdoc API reference.

Run it from the repo root with Pandoc installed:

    uv run --all-extras --with pdoc python docs/site/build.py

The site is written to build/docs-site/.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess  # noqa: S404  # runs pandoc and pdoc with fixed arguments
import sys
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent.parent
OUT = ROOT / "build/docs-site"
REPO = "https://github.com/gduguey/FinanceDashboard/blob/main"
API = "api/index.html"
"""The pdoc module reference, linked from the navigation but not rendered from Markdown."""
API_PACKAGES = ["trades", "accounting", "db", "http_api"]
"""The packages the wheel ships (`[tool.hatch.build.targets.wheel]` in pyproject.toml)."""

PAGES: dict[str, list[tuple[str, str, str]]] = {
    "Start here": [
        ("index", "Docs index", "docs/README.md"),
        ("setup", "Install and run", "README.md"),
        ("agents", "Rules for agents and contributors", "AGENTS.md"),
        ("writing", "Writing docs", "docs/WRITING.md"),
    ],
    "The whole app": [
        ("architecture", "Architecture", "docs/architecture.md"),
        ("schema", "Database schema", "docs/schema.md"),
        ("db-layer", "The Postgres layer", "src/db/README.md"),
        ("http-api-contract", "HTTP API contract", "docs/http-api-contract.md"),
        ("optimistic-concurrency", "Optimistic concurrency", "docs/optimistic-concurrency-versioning.md"),
        ("versioning", "Versioning", "docs/versioning.md"),
    ],
    "Running the server": [
        ("deploy", "Server runbook", "docs/deploy.md"),
        ("backups", "Backups", "docs/backups.md"),
        ("adr-0001", "ADR 1: SSH through Tailscale", "docs/adr/0001-ssh-through-tailscale.md"),
    ],
    "Investments": [
        ("trades-architecture", "Trades architecture", "docs/trades/architecture.md"),
        ("ledger", "The ledger", "docs/trades/ledger.md"),
        ("metrics", "Metrics and benchmarks", "docs/trades/metrics_and_benchmarks.md"),
        ("market-data", "Market data", "docs/trades/market_data.md"),
        ("cash-sitting", "Idle cash", "docs/trades/cash_sitting.md"),
        ("ibkr", "Interactive Brokers sync", "docs/trades/ibkr_flex_api.md"),
        ("glossary", "Glossary", "docs/trades/glossary.md"),
    ],
    "Spending and budgets": [
        ("accounting-architecture", "Accounting architecture", "docs/accounting/architecture.md"),
        ("categorization", "Categorization", "docs/accounting/categorization.md"),
        ("planning", "Budgets and goals", "docs/accounting/planning.md"),
        ("currency", "Currency handling", "docs/accounting/currency-handling.md"),
        ("adding-accounts", "Adding a bank", "docs/accounting/adding-accounts.md"),
        ("csv-import", "Canonical CSV import", "docs/accounting/canonical-csv-import.md"),
        ("category-tag-merging", "Merging categories and tags", "docs/accounting/category-tag-merging.md"),
    ],
    "Backlog": [
        ("known-gaps", "Known gaps", "docs/known-gaps.md"),
        ("remaining-work", "Remaining work", "docs/remaining-work.md"),
    ],
    "Reference": [
        ("hosting", "Hosting the handbook", "docs/site/HOSTING.md"),
    ],
}
LOOKUP = {(ROOT / path).resolve(): slug for pages in PAGES.values() for slug, _, path in pages}
ASSETS = {".svg", ".png", ".jpg", ".jpeg", ".gif"}


def navigation(current: str) -> str:
    """Return the sidebar, marking the current page.

    Returns
    -------
    str
        The sidebar's HTML.
    """
    groups = "".join(
        f'<div class="nav-group">{group}</div>'
        + "".join(
            '<a href="{}.html"{}>{}</a>'.format(slug, ' aria-current="page"' if slug == current else "", label)
            for slug, label, _ in pages
        )
        for group, pages in PAGES.items()
    )
    return groups + f'<div class="nav-group">API</div><a href="{API}">Module reference</a>'


def render_markdown(path: Path) -> str:
    """Render one Markdown file to HTML and rewrite its links for the site.

    Returns
    -------
    str
        The page body's HTML.
    """
    source = re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    markup = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],  # noqa: S607  # Pandoc is found on PATH, wherever brew or apt put it
        input=source,
        text=True,
        capture_output=True,
        check=True,
    ).stdout

    def target_of(url: str) -> tuple[Path, str] | None:
        target = urlsplit(html.unescape(url))
        if target.scheme or not target.path:
            return None
        return (path.parent / target.path).resolve(), target.fragment

    def link(match: re.Match[str]) -> str:
        url, label = match.groups()
        found = target_of(url)
        if found is None:
            return match.group()
        dest, fragment = found
        anchor = "#" + fragment if fragment else ""
        if dest in LOOKUP:
            return f'<a href="{LOOKUP[dest]}.html{anchor}">{label}</a>'
        if dest.is_relative_to(ROOT) and dest.exists():
            return f'<a href="{REPO}/{dest.relative_to(ROOT).as_posix()}{anchor}">{label}</a>'
        return match.group()

    def image(match: re.Match[str]) -> str:
        found = target_of(match.group(1))
        if found is None or found[0].suffix not in ASSETS or not found[0].exists():
            return match.group()
        name = found[0].relative_to(ROOT).as_posix()
        copy = OUT / "assets" / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(found[0], copy)
        return f'src="assets/{name}"'

    markup = markup.replace(
        "<table",
        '<div class="table-wrapper" tabindex="0" role="region" aria-label="Scrollable table"><table',
    ).replace("</table>", "</table></div>")
    markup = re.sub(r'src="([^"]+)"', image, markup)
    return re.sub(r'<a href="([^"]+)">(.*?)</a>', link, markup, flags=re.DOTALL)


def main() -> None:
    """Write the handbook and the API reference to build/docs-site/."""
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SITE / "site.css", OUT / "site.css")
    shutil.copytree(SITE / "fonts", OUT / "fonts", dirs_exist_ok=True)
    (OUT / ".nojekyll").touch()
    shutil.rmtree(OUT / "api", ignore_errors=True)
    subprocess.run(  # noqa: S603  # fixed package names and paths
        [sys.executable, "-m", "pdoc", *API_PACKAGES, "-d", "numpy", "-t", str(SITE / "pdoc"), "-o", str(OUT / "api")],
        cwd=ROOT,
        check=True,
    )
    for group, pages in PAGES.items():
        for slug, title, path in pages:
            nav = navigation(slug)
            body = render_markdown(ROOT / path)
            document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · FinanceDashboard handbook</title><link rel="stylesheet" href="site.css"></head>
<body><a class="skip-link" href="#content">Skip to content</a>
<header class="site-header">
<a class="site-title" href="index.html"><strong>FinanceDashboard</strong><span>Handbook</span></a>
<details class="mobile-nav"><summary>Menu</summary><nav>{nav}</nav></details></header>
<div class="shell"><nav class="sidebar" aria-label="Documentation">{nav}</nav>
<main class="page" id="content"><p class="breadcrumb">{group}</p><article>{body}</article></main></div>
</body></html>"""
            (OUT / f"{slug}.html").write_text(document, encoding="utf-8")


if __name__ == "__main__":
    main()
