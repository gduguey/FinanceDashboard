# Multi-stage Dockerfile: build frontend, build backend, final runtime

# Stage 1: Build Node/React frontend
#
# Node 22 and Debian, matching `.nvmrc`, `web/package.json`'s `engines` and
# every CI job's `node-version-file`. Two divergences used to sit here at
# once: Node 20 (now past end-of-life) against CI's 22, and Alpine's musl
# against CI's and the runtime stage's glibc. The bundle budget in
# `web/tooling/budget.ts` runs inside `npm run build`, so it was enforced in
# both places — but the numbers recorded against it were measured on 22, and
# a toolchain nobody measures on is not one to ship from.
# Every image below is pinned to an exact version and its digest, so a
# rebuild gets the same bytes as the last one; .github/dependabot.yml
# proposes each update as a PR instead of it arriving unannounced.
FROM node:22.24.0-bookworm-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070 AS frontend-builder
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./

# Vite bakes VITE_* vars into the built JS at build time, not read at
# runtime — so this has to arrive as a build arg (see docker-compose.yml's
# build.args), not an ordinary container env var. A silently-blank key
# would build fine and only fail once a browser loads the result, so this
# refuses to build at all instead — same "refuse rather than half-configure"
# call as AppRuntimeDatabaseSettings makes for DATABASE_URL_APP.
# (Docker's build linter flags any ARG/ENV named like a secret regardless of
# content — this one isn't: Clerk publishable keys are meant to ship inside
# browser JS, see trades.api.auth's own docstring on the same key.)
ARG VITE_CLERK_PUBLISHABLE_KEY
RUN test -n "$VITE_CLERK_PUBLISHABLE_KEY" || { echo "VITE_CLERK_PUBLISHABLE_KEY build arg is required" >&2; exit 1; }
ENV VITE_CLERK_PUBLISHABLE_KEY=$VITE_CLERK_PUBLISHABLE_KEY

# Optional — selects which landing page variant gets built in (see
# web/src/components/layout/landing-pages/index.ts). Unlike the Clerk key
# above, a blank value is fine: the frontend falls back to a code-level
# default rather than refusing to build.
ARG VITE_LANDING_PAGE
ENV VITE_LANDING_PAGE=$VITE_LANDING_PAGE

RUN npm run build

# Stage 2: Build Python environment
FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e AS python-builder
WORKDIR /app

# Grab the uv binary straight from its official image — no pip/curl install
# needed. Pinned, not `:latest`: the next line's `--locked` exists to refuse a
# build whose dependency versions were not the ones resolved locally, and a
# floating resolver undercuts that — two builds of the same commit could
# resolve differently. Bump this deliberately, the way any other dependency
# gets bumped.
COPY --from=ghcr.io/astral-sh/uv:0.8.22@sha256:9874eb7afe5ca16c363fe80b294fe700e460df29a55532bbfea234a0f12eddb1 /uv /usr/local/bin/uv

# Only what dependency resolution + the package build need
COPY pyproject.toml uv.lock README.md ./
COPY src/ src/

# --locked fails the build if uv.lock is out of sync with pyproject.toml,
# instead of silently re-resolving — same exact versions as local `uv sync`.
# --no-dev skips pytest/ruff/jupyter/etc; --extra pulls in the api+llm groups.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
RUN uv sync --locked --no-dev --extra api --extra llm

# Stage 3: Runtime image
FROM python:3.14.11-slim-trixie@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e
WORKDIR /app

# Install runtime dependencies: curl for health checks, and the PostgreSQL 18
# client tools for `pg_dump`/`pg_restore` (see db.backup). Their major version
# must match the postgres:18-alpine server in docker-compose.yml: a newer
# pg_dump writes settings an older server rejects on restore, which is what
# Debian's own packaged client (17, on trixie) did against the earlier 16
# server. So they come from PostgreSQL's own apt repository (PGDG), pinned to
# 18, rather than from whatever major Debian ships.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    && install -d /usr/share/postgresql-common/pgdg \
    && curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc \
        https://www.postgresql.org/media/keys/ACCC4CF8.asc \
    && . /etc/os-release \
    && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" \
        > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client-18 \
    && rm -rf /var/lib/apt/lists/*

# supercronic runs the scheduled jobs in deploy/crontab (the `scheduler`
# service in docker-compose*.yml). Pinned by version and by the checksum
# GitHub publishes for each release asset; Dependabot does not track it, so
# update both lines together by hand.
ARG TARGETARCH
ARG SUPERCRONIC_VERSION=v0.2.52
RUN case "$TARGETARCH" in \
        amd64) sha=e618162b8c48b42027460defcfebf68349011c99c65e263a9965623a035be48f ;; \
        arm64) sha=24b5a952bd025cb4d49f900b9c68e3d7c525e155296b08457cb9bc6514be2a1d ;; \
        *) echo "no supercronic checksum for architecture '$TARGETARCH'" >&2; exit 1 ;; \
    esac \
    && curl -fsSL -o /usr/local/bin/supercronic \
        "https://github.com/aptible/supercronic/releases/download/${SUPERCRONIC_VERSION}/supercronic-linux-${TARGETARCH}" \
    && echo "${sha}  /usr/local/bin/supercronic" | sha256sum -c - \
    && chmod 0755 /usr/local/bin/supercronic

# Copy Python virtual environment from builder
COPY --from=python-builder /opt/venv /opt/venv

# Copy source code
COPY src/ src/

# alembic.ini lives at the repo root, not under src/ — needed here so
# `alembic upgrade head` (run by CMD below on every container start) can
# find its own config and migration scripts.
COPY alembic.ini ./

# The scheduler container's job list (see deploy/crontab).
COPY deploy/crontab deploy/crontab

# Copy built frontend from builder
COPY --from=frontend-builder /app/web/dist/ web/dist/

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VENV_PATH="/opt/venv"

# Create non-root user for security, and an empty data mount point
# (real data always comes from the volume mount / Postgres / R2 at runtime,
# never baked into the image)
RUN useradd -m -u 1000 appuser && \
    mkdir -p data && \
    chown -R appuser:appuser /app
USER appuser

# Health check: verify FastAPI is responding
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expose ports
EXPOSE 8000

# Run migrations, then the FastAPI server — every container start, not a
# separate manual deploy step (see migration 817ace9deb09's own docstring
# for why a failed migration refusing to start the app is deliberate).
# Shell form (not the usual JSON-array CMD) specifically so `&&`/`exec` work
# without a separate entrypoint script — `exec` replaces this shell with
# uvicorn as PID 1, so it still receives signals (e.g. `docker stop`) directly.
# - Bind to 0.0.0.0 so it's accessible from outside the container
# - Use uvicorn directly (already installed via --extra api)
CMD alembic upgrade head && exec uvicorn trades.api:app --host 0.0.0.0 --port 8000
