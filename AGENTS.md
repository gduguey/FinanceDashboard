# AGENTS.md

A personal-finance web app: a FastAPI backend (`src/`) and a React frontend
(`web/`), on Postgres with Row-Level Security, signed in through Clerk, deployed
with Docker Compose to one VM. Multi-user, nothing live yet.

This file is the single source of truth for every coding agent; `CLAUDE.md`
imports it. Keep it short: add a line only after an agent repeats a mistake,
and prefer a test, lint or hook over prose.

## Commands (the CI gate)

```bash
uv sync --all-extras --locked
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest                     # DB tests need DATABASE_URL_TEST and DATABASE_URL_APP, else they skip
cd web && npm ci && npm run lint && npm run format:check && npm run check && npm run typecheck && npm run test && npm run build
uv run python -m trades.api.export_openapi && cd web && npm run generate:schema && npx biome format --write src/types/schema.ts   # after any API change
```

CI (`.github/workflows/`) runs all of the above, plus migrations up, `alembic check`
and down against a real Postgres 18. Run the parts your change touches and say which
ones you ran before calling a change done. Without a local Postgres, push and let CI
run the database tests.

## Rules

- **Every PR into `main` bumps `version`** in `pyproject.toml` *and* the
  `personalfinances` entry in `uv.lock`; CI fails otherwise. In a stack, versions
  climb at every level. See `docs/versioning.md`.
- **Tenant data is isolated by RLS derived from the schema** (`db.tenant`). A new
  table with a `user_id` gets its policy automatically; a table without one is
  either reference data or needs an `RLS_EXEMPT` entry with a reason. Read
  `src/db/README.md` before touching models or migrations, and use the
  `db-migration` skill.
- **Migrations run on every container start.** A deployed revision is never edited;
  a change ships as a new revision.
- **Secrets never enter the transcript or git.** Refer to a setting by name. The
  `.env*` files (except `.env.example`) are off limits to read; on the VM, move a
  value by its name, never print it. The repo is public: no IPs, emails, tailnet
  names or account ids in commits.
- **Deploy only through `deploy/*.sh`**, never a bare `docker compose up` on the VM
  (it skips the build arguments the frontend needs). Use the `deploy-staging` skill.
- **The server is reached only over Tailscale** (`ssh oci-finance-dashboard`). No
  public SSH port exists; see `docs/deploy.md`.
- **Postgres server and client tools share one major version** (18): the compose
  images, `postgresql-client-18` in `deploy/Dockerfile`, and CI's service and runner.
- A person merges PRs. Never merge one.

## Where things are

- `src/trades/`, `src/accounting/`: the two domains, each with `api/`, `db/`,
  `ledger/`, `dashboard/`. `src/db/`: the shared Postgres layer (sessions, RLS,
  encryption, backups). `src/migration/`: Alembic.
- `web/`: Vite + React + TypeScript, Biome for lint and format. `web/src/types/schema.ts`
  is generated from the API; never edit it by hand.
- `deploy/`: Dockerfiles, compose files, Caddyfiles, `crontab`, deploy scripts.
- `docs/`: [the index](docs/README.md) lists every doc and where a new one goes.
  Write and review prose with the `doc-writing` skill ([`docs/WRITING.md`](docs/WRITING.md)),
  and run `python docs/check_links.py` after touching any Markdown.
