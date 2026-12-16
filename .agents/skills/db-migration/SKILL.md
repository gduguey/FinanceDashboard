---
name: db-migration
description: Add or change a FinanceDashboard database table, column, index, trigger or function, and ship it as an Alembic migration that keeps Row-Level Security intact. Use whenever you edit SQLAlchemy models under src/*/db/, write a migration in src/migration/versions/, or touch db.tenant, RLS or the app_runtime role.
---

# Database migrations

Read `src/db/README.md` first: primary-key patterns, wipe-and-reinsert vs.
upsert, RLS, the two roles. This skill is the checklist.

## Rules

- **Migrations run on every container start** (`alembic upgrade head` in the
  Dockerfile's `CMD`). A failed migration keeps the app down, on purpose.
- **Never edit a revision that has been deployed.** A database that ran it will
  not run it again; ship a new revision (`000000000004` explains a real case).
  Revision ids are sequential: `00000000000N`, `down_revision` the previous one.
- **RLS comes from the schema.** A table with a `user_id` column gets the
  `user_isolation` policy, `ENABLE` and `FORCE` from `db.tenant`. A new tenant
  table's migration emits `enable_rls_statements(...)` for it. A table with no
  `user_id` is reference data, or goes in `db.tenant.RLS_EXEMPT` with a written
  reason.
- **Two roles.** Migrations run as the owner (`DATABASE_URL`); the app serves
  requests as `app_runtime` (`DATABASE_URL_APP`), which RLS applies to. The
  baseline's grants do not reach a table created later, so a new table's
  migration grants `app_runtime` its DML itself.
  `000000000003_sync_runs.py` is the model for both points.
- **Functions and triggers** are invisible to autogenerate. Keep their SQL in
  the owning module (e.g. `accounting.db.projection`) and have the migration
  import it.
- Ids are minted with `uuid7()` at insert; see "Ids" in `src/db/README.md`.

## Steps

1. Change the models.
2. Write the revision by hand, or autogenerate and then read every line
   (autogenerate misses functions, triggers, RLS and grants).
3. Write `downgrade()` too: CI runs `alembic downgrade base`.
4. Against a local Postgres 18 (README's `docker run`):
   ```bash
   uv run alembic upgrade head && uv run alembic check && uv run alembic downgrade base && uv run alembic upgrade head
   uv run pytest tests/db/test_rls_coverage.py tests/db/test_rls_isolation.py
   ```
   Without Postgres here, push and let CI's `migrations` job run them; say so.
5. If the API's shape changed, regenerate `web/src/types/schema.ts` (see AGENTS.md).
6. Deploy to staging (`deploy-staging` skill) and check the app starts healthy:
   that proves the migration ran on a real database.
