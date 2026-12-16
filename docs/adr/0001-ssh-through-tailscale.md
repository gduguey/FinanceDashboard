# 1. Reach the server over Tailscale, not a public SSH port

Date: 2026-12-16. Status: accepted.

## Context

The app runs on one Oracle Cloud VM. Until now it accepted SSH on public port
22, from any address, with keys that lived on one laptop each. Losing or wiping
that laptop meant losing access, and the open port drew constant login attempts
from the internet.

The options were:

- **Public SSH with keys** (what we had): one more public door, keys tied to a
  machine.
- **Oracle Cloud Bastion**: no public port, but sessions expire after a few
  hours, each one is created by hand, and it is specific to Oracle.
- **Tailscale SSH**: the VM joins a private network tied to an account; any
  machine signed in to that account can reach it, and nothing else can.

## Decision

Use Tailscale SSH. The VM is in the owner's tailnet, Tailscale SSH is on
(`tailscale up --ssh`), and the tailnet policy allows only non-root users, in
`check` mode (a fresh sign-in at least every 12 hours). The VM's key expiry is
disabled, so the server never drops off the network on its own. Public port 22
is closed in the Oracle security list; the only public port is the website's
HTTPS.

## Consequences

- A new laptop gets access by signing in to Tailscale with the same account;
  no key is copied anywhere.
- Access now depends on Tailscale's coordination service. If it is down, or the
  VM's Tailscale is broken, the break-glass path in
  [docs/deploy.md](../deploy.md#break-glass-tailscale-is-down) applies: open
  port 22 to one address for the repair, then close it.
- Losing the Tailscale account means losing access. Its sign-in has to stay
  protected like any other admin account.
