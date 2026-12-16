#!/bin/bash
# Deploy the current main branch to the VM and restart the stack.
# Usage: ./deploy/deploy.sh <ssh-host>
# Example: ./deploy/deploy.sh oci-finance-dashboard   (using an entry in ~/.ssh/config)

set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: $0 <ssh-host>"
    exit 1
fi

HOST="$1"
REMOTE_DIR='$HOME/FinanceDashboard'

echo "==> Deploying to $HOST"
ssh "$HOST" "
    set -euo pipefail
    cd $REMOTE_DIR
    git checkout main
    git pull --ff-only origin main
    # One secrets file per container (see .env.example for what goes where).
    for f in .env.docker .env.docker.postgres .env.docker.caddy; do
        if [ ! -f \$f ]; then
            echo \"No \$f found on the VM yet. Create it (chmod 600) before deploying; see .env.example.\"
            exit 1
        fi
    done
    VERSION=\$(grep -m1 '^version = ' pyproject.toml | sed -E 's/version = \"(.*)\"/\1/')
    if [ -z \"\$VERSION\" ]; then
        echo \"::error:: could not read version from pyproject.toml — aborting rather than deploying the docker-compose.yml 'dev' fallback tag\"
        exit 1
    fi
    # docker-compose.yml's build.args reads this from the shell env, not
    # from .env.docker directly (Compose's own interpolation never reads a
    # file that isn't literally named .env) — so pull it out here instead.
    VITE_CLERK_PUBLISHABLE_KEY=\$(grep -m1 '^CLERK_PUBLISHABLE_KEY=' .env.docker | cut -d= -f2- || true)
    if [ -z \"\$VITE_CLERK_PUBLISHABLE_KEY\" ]; then
        echo \"::error:: CLERK_PUBLISHABLE_KEY missing from .env.docker — aborting rather than building a frontend with no Clerk key\"
        exit 1
    fi
    # Optional — which landing page variant to build in (see
    # web/src/components/layout/landing-pages/index.ts). Blank is fine: the
    # frontend falls back to a code-level default when unset.
    VITE_LANDING_PAGE=\$(grep -m1 '^LANDING_PAGE=' .env.docker | cut -d= -f2- || true)
    echo \"==> Building image tagged \$VERSION\"
    APP_VERSION=\"\$VERSION\" VITE_CLERK_PUBLISHABLE_KEY=\"\$VITE_CLERK_PUBLISHABLE_KEY\" VITE_LANDING_PAGE=\"\$VITE_LANDING_PAGE\" docker compose -f deploy/docker-compose.yml up -d --build
    # Host-wide prune of dangling images only. The VM also runs the staging
    # stack, whose tagged images and running containers this never touches.
    docker image prune -f
"
echo "==> Done. Tail logs with: ssh $HOST 'cd $REMOTE_DIR && docker compose -f deploy/docker-compose.yml logs -f'"
