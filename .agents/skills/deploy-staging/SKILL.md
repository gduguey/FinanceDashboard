---
name: deploy-staging
description: Deploy a branch of FinanceDashboard to the staging server and check it worked. Use whenever you deploy, redeploy or reset staging, QA a PR on staging, or need to run anything on the VM.
---

# Deploy to staging

Staging is a Docker Compose project (`-p staging`) in `~/FinanceDashboard-staging`
on the VM, reached only over Tailscale as `oci-finance-dashboard`.
`docs/deploy.md` is the full runbook.

## Deploy

1. The branch is pushed to GitHub. The VM builds from GitHub, not from your disk.
2. If the branch was rebased or force-pushed since staging last ran it, reset the
   VM's clone first (the script pulls with `--ff-only` and stops otherwise):
   ```bash
   ssh oci-finance-dashboard 'cd ~/FinanceDashboard-staging && git status --short && git fetch origin && git checkout <branch> && git reset --hard origin/<branch>'
   ```
   `git status --short` must print nothing first; anything there is someone's
   hand edit on the VM, so stop and ask.
3. Run the deploy in the background; it takes 5–15 minutes on the VM's one CPU:
   ```bash
   ./deploy/deploy-staging.sh oci-finance-dashboard <branch>
   ```
   Never switch branches in the checkout you ran it from while it runs: bash reads
   the script as it goes.

## Check it

All of these, every time:

```bash
ssh oci-finance-dashboard 'docker ps --format "table {{.Names}}\t{{.Image}}\t{{.Status}}"'
curl -sS -D - -o /dev/null https://<staging-domain>:8443/health
```

- Every container is `Up`, and `api` is `(healthy)`. The image tag is the
  branch's `pyproject.toml` version.
- `/health` answers `200` with `strict-transport-security`, `x-frame-options`
  and no `server` header.
- Right after a reset, Caddy needs a minute or two to get a new certificate; a
  TLS error in that window is expected. Check again before calling it broken.
- For a frontend or sign-in change, open the page in a browser and read the
  console. Signing in needs the owner's own Clerk login: ask them.

## Reset

`./deploy/reset-staging.sh oci-finance-dashboard` deletes staging's database,
certificates and `data/`. Every account must sign up again: tell the owner.

## On the VM

- Secrets are in `.env.staging`, `.env.staging.postgres` and `.env.staging.caddy`.
  Never `cat`, `grep` or `docker compose config` them where output is shown. To
  move a setting, select it by name into the other file
  (`grep -E '^NAME=' a >> b`) and print only names (`cut -d= -f1`).
- Logs: `docker logs --since 1h staging-finance-<dashboard|scheduler|caddy|postgres>`.
- `sudo` is available; a reboot (`sudo systemctl reboot`) brings everything back in
  about a minute.
