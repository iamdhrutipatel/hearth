<h1 align="center">Hearth</h1>
<p align="center">
  <a href="https://www.gnu.org/licenses/agpl-3.0"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue.svg" alt="License: AGPL-3.0" /></a>
  <a href="https://github.com/securo-finance/securo"><img src="https://img.shields.io/badge/fork%20of-Securo-5865F2.svg" alt="Fork of Securo" /></a>
</p>

<p align="center">
<strong>Hearth</strong> is a self-hosted personal and household finance app, a personal fork of <a href="https://github.com/securo-finance/securo">Securo</a>. It runs entirely on your own infrastructure, giving you and your household full visibility into accounts, spending, and habits without surrendering your financial data to third parties. Hearth tracks upstream Securo closely and adds only a thin layer of branding and deployment on top.
</p>

## Attribution

**Hearth is built on [Securo](https://github.com/securo-finance/securo), licensed under [AGPL-3.0](LICENSE).**

The core application, every feature listed below, is the work of the Securo project and its contributors. Hearth is a thin **branding and deployment layer** on top of that work: it does not reimplement the app, and it does not claim Securo's features as its own. Upstream copyright and the AGPL-3.0 license are preserved in full (see [LICENSE](LICENSE)).

If you want the canonical project, its docs, demo, and community, go to **[Securo](https://github.com/securo-finance/securo)** ([website](https://usesecuro.com/) · [demo](https://demo.usesecuro.com/) · [roadmap](https://www.usesecuro.com/roadmap) · [docs](https://docs.usesecuro.com/)).

## What Hearth adds

On top of upstream Securo, this fork currently contributes only:

- **The Hearth name and branding** in place of Securo's.
- **Build-from-source deployment**: the production stack is built locally from this repository rather than pulled as prebuilt upstream images (see [Quickstart](#quickstart)).
- **A documented fork workflow** for staying in step with upstream Securo, in [HEARTH.md](HEARTH.md).

There are no functional features beyond those. Everything else is Securo, unchanged.

## Quickstart

Hearth builds the production stack from source in this repository:

```bash
cp .env.example .env   # then fill in your values (SECRET_KEY, optional bank-sync and OIDC settings, etc.)
docker compose -f docker-compose.prod.yml build && docker compose -f docker-compose.prod.yml up -d
```

Environment configuration lives in `.env`. Set it before bringing the stack up.

Then open http://localhost:3000 (or your `FRONTEND_PORT`) and create an account.

This quickstart is for a **fresh install**. If you already have a running install with data, do not rebuild it this way: follow the backup and update steps in [HEARTH.md](HEARTH.md) first.

## Branch model

- **`main`** is an exact mirror of upstream Securo's `main`. It is never edited directly.
- **`hearth`** is the default and working branch, carrying the Hearth changes described above.

See [HEARTH.md](HEARTH.md) for the fork workflow and [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow.

## Features (Securo)

The following is **Securo's feature set**, inherited unchanged by Hearth:

- Multi-account management with running balances
- Transaction management with search, filters, and CSV export
- File import (OFX, QIF, CAMT, CSV)
- Auto-categorization rules engine
- Recurring transactions, budgets, and loan/financing tracking
- Goals and savings targets with progress tracking
- Asset management with valuation tracking and growth rules
- Portfolio performance: time-weighted returns, compared against market indices from Yahoo Finance and the Índice DI from the Central Bank of Brazil (Ipeadata as a fallback). These are only contacted when you search for or compare against an index; `PERFORMANCE_BENCHMARKS_ENABLED=false` turns them off
- Holdings added after they were bought can have the missing days filled in from their symbol's daily closes on Yahoo Finance, on request, so their value and return follow the market from the first purchase.
- Reports: Net Worth and Income vs Expenses with category sparklines
- Notifications in the app for what needs you, each kind on or off per person
- Multi-currency support with automatic FX conversion
- Multi-user support with workspaces, roles, and an admin panel
- Passkeys, two-factor authentication (TOTP), and OIDC single sign-on
- Bank sync via providers (Pluggy, Enable Banking, SimpleFIN, extensible)
- AI Agents (optional): self-hosted LLM chat with tool-use over your data

Optional capabilities (bank sync, login and security, exchange rates, timezone, attachment storage, plugins, document reading, AI Agents) are off by default and configured through environment variables or the admin settings. For their setup, follow **[Securo's documentation](https://docs.usesecuro.com/)** and `.env.example`. The configuration keys are unchanged in this fork.

### Tech stack

| Layer | Stack |
|-------|-------|
| Backend | FastAPI, SQLAlchemy, Alembic, Celery |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Database | PostgreSQL (pgvector) |
| Queue | Redis + Celery |

## AI-Assisted Development

Parts of this codebase were built with help of AI. All code is human-reviewed and no data leaves your environment.

Contributing with AI is welcome. Whatever wrote the diff, you own its quality, its fit with where Hearth is going, and everything that happens after it merges. See [Using AI](CONTRIBUTING.md#using-ai).

## Development

```bash
# Run backend tests (Python version in backend/.python-version)
cd backend
uv sync --all-extras
uv run pytest

# Rebuild after dependency changes
docker compose up --build
```

After changing dependencies, run `backend/scripts/lock.sh` and commit `backend/uv.lock`. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full checks.

If you have [mise](https://mise.jdx.dev/) installed, it can set up and drive both sides for you:

```bash
mise //...:install    # installs the pinned Python plus all backend and frontend deps
mise backend:install  # backend tools and deps only
mise backend:test     # backend tests
mise frontend:install # frontend deps
mise frontend:lint    # frontend lint
mise frontend:build   # frontend type check + build
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

Hearth is licensed under the **[GNU Affero General Public License v3.0](LICENSE)**, the same license as upstream Securo.

- You may use, modify, and distribute this software freely.
- **Network-use clause:** if you run a modified version as a network service, you must offer its complete source code to the users who interact with it over the network.
- Any derivative work, including Hearth itself, must remain licensed under AGPL-3.0.

Upstream Securo copyright and license notices are retained; this fork does not relicense their work. By contributing to Hearth, you agree your contributions are licensed under AGPL-3.0.
