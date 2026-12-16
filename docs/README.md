# Docs

Every doc in the repo, and where a new one goes. Start with
[architecture.md](architecture.md), then the architecture page of the module you
are changing. To write or edit a doc, follow [WRITING.md](WRITING.md).

## Where things live

The test: **if the code would be wrong when the doc changes, the doc goes in the
repo**, and changes in the same PR as the code it describes.

| What | Where |
|---|---|
| Rules every coding agent follows | [`AGENTS.md`](../AGENTS.md) |
| How the code, data and server work | This folder, or a `README.md` next to the code |
| A decision that shapes the code, once made | [`adr/`](adr/), one numbered file per decision |
| Something we decided never to do | `.out-of-scope/`, one file per topic |
| An idea or fix for later | A GitHub issue, written as behaviour |
| Plans, research and notes while working | `.scratch/`, which git ignores |
| Terms shown to users | [trades/glossary.md](trades/glossary.md), mirrored in `web/src/lib/glossary.ts` |

Each doc below is one of four types, so you know what to expect from it:
**reference** (facts to look up), **explanation** (how and why something works),
**how-to** (steps for one task), or **decision** (what was chosen and why).

## The whole app

- [architecture.md](architecture.md): how `trades`, `accounting` and `db` fit into
  the one FastAPI app. Explanation.
- [schema.md](schema.md): every table, column, constraint, index and RLS policy.
  Reference.
- [../src/db/README.md](../src/db/README.md): the shared Postgres layer: ids, roles,
  RLS, encryption, backups. Explanation.
- [http-api-contract.md](http-api-contract.md): what the HTTP API promises: methods,
  status codes, bodies, and why. Reference.
- [optimistic-concurrency-versioning.md](optimistic-concurrency-versioning.md):
  which writes carry a version and which deliberately do not. Explanation.
- [versioning.md](versioning.md): SemVer policy, what CI's version check enforces,
  how the image is tagged. Reference.

## Running the server

- [deploy.md](deploy.md): the server runbook: access, deploys, logs, secrets,
  recovery. How-to.
- [backups.md](backups.md): what is backed up, when, and how to restore it.
  Explanation.
- [adr/0001-ssh-through-tailscale.md](adr/0001-ssh-through-tailscale.md): why the
  server has no public SSH port. Decision.

## Investments (`trades`)

- [trades/architecture.md](trades/architecture.md): module map, conventions, data
  layout. Explanation.
- [trades/ledger.md](trades/ledger.md): event types, replay, lots, cash flows.
  Explanation.
- [trades/metrics_and_benchmarks.md](trades/metrics_and_benchmarks.md): XIRR, TWR,
  NAV, counterfactuals. Reference.
- [trades/market_data.md](trades/market_data.md): Yahoo prices, FRED CPI, HYSA
  rates. Explanation.
- [trades/cash_sitting.md](trades/cash_sitting.md): idle-cash detection and
  suggestions. Explanation.
- [trades/ibkr_flex_api.md](trades/ibkr_flex_api.md): syncing from Interactive
  Brokers. How-to.
- [trades/glossary.md](trades/glossary.md): plain-language definitions of the
  dashboard's terms. Reference.

## Spending and budgets (`accounting`)

- [accounting/architecture.md](accounting/architecture.md): module map, canonical
  ledger schema, core conventions. Explanation.
- [accounting/categorization.md](accounting/categorization.md): categories, tags,
  rules, AI suggestions, splitting, transfer and duplicate detection. Explanation.
- [accounting/planning.md](accounting/planning.md): budgets and goals, including
  automations. Explanation.
- [accounting/currency-handling.md](accounting/currency-handling.md): multi-currency
  conversion, and adding a currency. Explanation and how-to.
- [accounting/adding-accounts.md](accounting/adding-accounts.md): teaching the app
  a new bank's export format. How-to.
- [accounting/canonical-csv-import.md](accounting/canonical-csv-import.md): the
  fallback CSV importer for a bank with no dedicated one. How-to.
- [accounting/category-tag-merging.md](accounting/category-tag-merging.md): what
  renaming, merging or deleting a category or tag rewrites. Reference.

## Backlog

These two predate the rule that ideas for later become GitHub issues. Move an item
to an issue when you next touch it.

- [known-gaps.md](known-gaps.md): gaps that are known and accepted, with the
  reasoning.
- [remaining-work.md](remaining-work.md): the triaged backlog from the five-PR
  refactor (`v1.2.0` to `v1.7.0`), with stable item ids.

## Writing docs

- [WRITING.md](WRITING.md): how to write a doc, a PR description or a comment here.
- [site/HOSTING.md](site/HOSTING.md): how these docs and an API reference are built
  into the handbook website, and how to add a page. How-to.
- `python docs/check_links.py` checks every relative link and heading anchor in the
  repo's Markdown. CI runs it on every PR into `main`.
