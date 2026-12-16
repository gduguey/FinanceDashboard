# Deploying and running the server

How the app runs in the cloud, and the commands for the jobs that come up:
reaching the server, deploying, reading logs, changing a secret, recovering.
Why SSH goes through Tailscale is in
[adr/0001-ssh-through-tailscale.md](adr/0001-ssh-through-tailscale.md).

## What runs where

One Oracle Cloud VM (Ubuntu, Arm, UTC clock) runs Docker. Each stack is a
Docker Compose project from its own clone of this repo:

| Stack | Clone on the VM | Compose file | Public port |
|---|---|---|---|
| Staging | `~/FinanceDashboard-staging` | `deploy/docker-compose.staging.yml`, project `staging` | 8443 (HTTPS) |
| Production | `~/FinanceDashboard` (not created yet) | `deploy/docker-compose.yml` | 80 and 443, once launched |

Each stack has four containers:

- **caddy**: the only container with a public port. Gets the TLS certificate,
  adds the browser security headers, and forwards to the app.
- **api**: the FastAPI app and the built frontend. Runs `alembic upgrade head`
  on every start.
- **scheduler**: the same image as the app, running `deploy/crontab` (the daily
  database backup and the market-data syncs). See [backups.md](backups.md).
- **postgres**: the database. Reachable only from the other containers and
  from the VM itself on `127.0.0.1`.

The Oracle security list allows only the public ports above. SSH, the
database and everything else are closed to the internet.

## Getting access from a new computer

1. Install Tailscale and sign in with the account that owns the tailnet.
2. Add this to `~/.ssh/config`, with the VM's name from the Tailscale admin
   console:

   ```
   Host oci-finance-dashboard
       HostName <vm-tailscale-name>
       User ubuntu
   ```

3. `ssh oci-finance-dashboard`. Tailscale asks you to sign in again in the
   browser at most every 12 hours.

No SSH key needs copying: Tailscale checks who you are.

## Deploying staging

```bash
./deploy/deploy-staging.sh oci-finance-dashboard <branch>
```

It checks out the branch on the VM, rebuilds the images and restarts the
stack. The build takes several minutes on the VM's single CPU, longer when the
Caddy image is rebuilt.

The script pulls with `--ff-only`, so it refuses a branch that was rebased and
force-pushed since the last deploy. Reset the VM's clone to GitHub first:

```bash
ssh oci-finance-dashboard 'cd ~/FinanceDashboard-staging && git fetch origin && git checkout <branch> && git reset --hard origin/<branch>'
```

Then check it:

```bash
curl -sI https://<staging-domain>:8443/health
```

The answer is `200`, carries `strict-transport-security` and the other
headers from `deploy/Caddyfile.staging`, and has no `server` header.

`./deploy/reset-staging.sh oci-finance-dashboard` wipes staging's database,
certificates and `data/` folder and rebuilds. Every account has to sign up
again afterwards.

## Deploying production

`./deploy/deploy.sh oci-finance-dashboard` deploys `main`. Production has never
been deployed; see [Before production](#before-production).

## Secrets

Each stack keeps its secrets in three files at the root of its clone, one per
container, each `chmod 600`. `.env.example` lists every setting and which file
it belongs in.

| File (staging / production) | Read by | Holds |
|---|---|---|
| `.env.staging` / `.env.docker` | api, scheduler | everything the app needs |
| `.env.staging.postgres` / `.env.docker.postgres` | postgres, api, scheduler | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |
| `.env.staging.caddy` / `.env.docker.caddy` | caddy | `PUBLIC_DOMAIN`, and `DUCKDNS_API_TOKEN` on staging |

To change one, edit the file on the VM (`nano`), then run the deploy script
again: it recreates the containers whose settings changed. A bare
`docker compose up` on the VM does not work: without the script's
`APP_VERSION` and Clerk build argument it tries to rebuild the image and
fails.

Never `cat` or `grep` these files where the output is logged or shared.

## Logs

```bash
ssh oci-finance-dashboard 'docker ps'
ssh oci-finance-dashboard 'docker logs --since 1h staging-finance-dashboard'
ssh oci-finance-dashboard 'docker logs --since 48h staging-finance-scheduler'
ssh oci-finance-dashboard 'docker logs --since 1h staging-finance-caddy'
```

Production's containers drop the `staging-` prefix. Each container keeps about
30 MB of logs.

## Monitoring

The `uptime` workflow (`.github/workflows/uptime.yml`) checks every 15 minutes
that `$UPTIME_URL/health` answers `200` and that its certificate has more than
14 days left. `UPTIME_URL` is a repository variable, set to staging today. A
failed run is GitHub's notification.

## Updates and reboots

- **Ubuntu** installs security updates by itself (`unattended-upgrades`). When
  one needs a reboot, `/var/run/reboot-required` exists. Reboot with
  `ssh oci-finance-dashboard 'sudo systemctl reboot'`: Docker and every
  container (`restart: unless-stopped`) and Tailscale come back on their own,
  in about a minute.
- **Container images** are pinned to an exact version and digest. Dependabot
  opens a PR each month with updates; deploying the merged PR applies them.
  Postgres major versions are left out: moving one means recreating the data
  volume and changing `postgresql-client-18` in `deploy/Dockerfile` with it.
- **supercronic** in `deploy/Dockerfile` is pinned by hand: update its version
  and both checksums together.

## Break-glass: Tailscale is down

If `ssh oci-finance-dashboard` cannot connect and the Tailscale status page
shows no outage, the VM's Tailscale is likely broken. To repair it:

1. In the Oracle Cloud console, add an ingress rule to the VM's subnet security
   list: TCP port 22, source your own public address as `/32`.
2. `ssh -i <your Oracle key> ubuntu@<the VM's public IP>`. Your Oracle key is
   in the password manager.
3. Fix Tailscale (`sudo systemctl restart tailscaled`, `sudo tailscale up --ssh`).
4. Delete the ingress rule.

The instance's **console connection** in the Oracle console (a serial
console) also works with no open port, and is the way in if the VM's network
itself is broken.

## Clerk

Sign-in goes through Clerk. Each stack needs, in its app secrets file:

- `CLERK_PUBLISHABLE_KEY` and `CLERK_SECRET_KEY`, from the Clerk dashboard's
  **API Keys** page. The publishable key is baked into the frontend at build
  time.
- `CLERK_WEBHOOK_SIGNING_SECRET`, shown once when you create the webhook: in
  the Clerk dashboard, **Webhooks → Add Endpoint**, URL
  `https://<domain>[:<port>]/api/webhooks/clerk`, subscribed to `user.created`
  and `user.deleted`. The app creates a user's row when Clerk reports the
  sign-up (`trades.api.webhooks`).
- `PUBLIC_DOMAIN`, and `PUBLIC_PORT=8443` on staging. The app accepts a session
  only when it was issued for exactly that origin, port included
  (`trades.api.auth`).

## Before production

- A Clerk production instance, which needs a domain you control (DuckDNS
  cannot host Clerk's DNS records). Add its own host to the content security
  policy in `deploy/Caddyfile`.
- Open ports 80 and 443 in the Oracle security list. Staging's 8443 stays.
- A separate R2 bucket for production: both stacks prune old backups under the
  same `backups/postgres/` prefix.
- Point `UPTIME_URL` at production.
- Once the report-only content security policy has logged no violations for a
  week, enforce it; raise HSTS to a year once production has run for a while.
