# Hosting the handbook

The handbook is the Markdown in `docs/`, plus `README.md`, `AGENTS.md` and
`src/db/README.md`, rendered as a styled site with an API reference generated from
the docstrings of `trades`, `accounting`, `db` and `http_api`. It's a public GitHub
Pages site, like the repository it's built from: anyone with the link can read it.

## Build and view it locally

You need [Pandoc](https://pandoc.org/installing.html) (`brew install pandoc`). From the
repo root:

```bash
uv run --all-extras --with pdoc python docs/site/build.py
uv run python -m http.server 8000 --bind 127.0.0.1 --directory build/docs-site
```

Open `http://127.0.0.1:8000`. The build writes to `build/docs-site/`, which git
ignores.

## Add a page

1. Write the doc in `docs/` and add it to [the docs index](../README.md).
2. Add a line to `PAGES` in `docs/site/build.py`: a slug, the sidebar label, and the
   Markdown path.

Links between Markdown files become links between site pages. A link to any other
file in the repo points to that file on GitHub.

## Publishing

The `Deploy handbook` workflow (`.github/workflows/handbook.yml`) builds the site
and deploys it to GitHub Pages. It runs on every push to `main` that touches the
docs, the Python source, `README.md` or `AGENTS.md`. You can also start it from
**Actions > Deploy handbook > Run workflow**.

One-time setup, done in the repository's settings:

1. In **Settings > Pages**, set the source to **GitHub Actions**.
2. In **Settings > Environments > github-pages**, limit deployments to the `main`
   branch.
3. Run the workflow once and open the URL it prints.

## What goes public

Everything on the site is already public in the repository. The site adds no
secrets, and the build reads no `.env` file. Before adding a page, check it against
the public-repo rules in [WRITING.md](../WRITING.md#repo-conventions).

## What the API reference leaves out

pdoc imports each module to document it, with every optional extra installed. It
skips nothing today. It warns that it can't resolve the type parameters `ItemT`
and `WindowUnitT` in `http_api.pagination`; those annotations show as plain text.

## How it looks

The site matches the web app: the same neutral palette and Geist font as
`web/src/index.css`. The doc pages take their style from `site.css`; the API pages from
`pdoc/theme.css`, `pdoc/custom.css` and `pdoc/frame.html.jinja2`. The Geist font in
`fonts/` ships under the SIL Open Font License (`fonts/Geist-LICENSE.txt`).
