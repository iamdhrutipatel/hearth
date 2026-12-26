# hearth: instructions for AI assistants

hearth is `iamdhrutipatel/hearth`, a personal fork of `securo-finance/securo`.
This folder is both the development clone and the install that runs the live
finance app.

`AGENTS.md` belongs to Securo and changes with its releases, so it is kept
unedited apart from a pointer to this file (see Fork changes to Securo
files). Where the two differ, this file wins. In particular, `AGENTS.md`
sections about branches, PR flow, upstream sync and checks do not apply here.
Its feature map and the rules the code keeps still apply.

## Safety note: the old Lovenest data volumes

> The previous Lovenest-based app keeps its data in the `securo_*` Docker
> volumes, and its database has Lovenest-only migrations applied. This branch
> uses the Compose project name `hearth`, so it works in its own `hearth_*`
> volumes and never touches the old ones. Never point this code at the
> `securo_*` volumes: Lovenest and Securo reuse the same migration numbers
> for different changes, so Alembic would mis-handle that database. The old
> app and its history are kept on the `hearth-lovenest-archive` branch as a
> rollback.

## Branches and remotes

| Branch | Role | Changes only by |
| --- | --- | --- |
| `hearth` | Default branch, the code the app runs | A merged PR |
| `main` | Mirror of `securo-finance/securo:main` | Fast-forward from `upstream/main` |

| Remote | Repository |
| --- | --- |
| `origin` | `iamdhrutipatel/hearth` |
| `upstream` | `securo-finance/securo` |

Pass `--repo` to every `gh` command: no default repository is set, and in a
fork `gh` may pick the parent. Issues are enabled on `iamdhrutipatel/hearth`
and track the work on Hearth. Bugs in Securo itself belong on Securo's
tracker, which is public: open one there only when the user asks.

## Making a change

1. Open an issue on `iamdhrutipatel/hearth` for the piece of work, with the
   matching template: Bug Report for a bug, Feature Request for anything
   else, such as a feature, docs or a chore.
2. Branch from an up-to-date `hearth` as
   `<type>/<issue>-<short-description>`, for example
   `fix/6-frontend-version-label`.
3. Commit with a Conventional Commit subject, for example
   `docs: add hearth instructions`. Add no AI attribution: no
   `Co-Authored-By` trailer and no "Generated with" line.
4. Run the checks in `.pr-preparation.yml` for the areas you changed.
5. Push to `origin` and open a PR into `iamdhrutipatel/hearth:hearth` whose
   description includes `Closes #<issue>`, so merging it closes the issue.

The `pr-preparation` skill automates steps 2 to 5 and reads its project rules
from `.pr-preparation.yml`. When the branch name carries the issue number, it
adds `Closes #<issue>` to the PR description.

A PR that adds a hearth-only feature, for example something for the household,
also adds a bullet to "What Hearth adds" in `README.md` in the same PR, so the
README stays an accurate list of what this fork does beyond Securo. Put the
feature in new hearth-only files where you can, and keep edits to Securo's own
files small.

Open a PR to Securo only when the user asks for it: branch from `main`, then
PR to `securo-finance/securo:main`. That PR is public. It must not contain
hearth-only commits or files, such as this file or `.pr-preparation.yml`.

## Checks

The `checks` in `.pr-preparation.yml` mirror `.github/workflows/hearth-ci.yml`.
Hearth CI also checks that `VITE_APP_VERSION` and the `hearth-backend` and
`hearth-frontend` image tags in `docker-compose.prod.yml` match the `version` in
`backend/pyproject.toml` (`.github/ci/hearth_check_version.py`), so a sync PR
that misses the version bump fails.
Backend `pytest` runs only in CI, because it needs the Postgres service the
workflow starts. `uv` may be missing; ask before installing it.

## Updating from upstream

1. Fast-forward the mirror:

   ```bash
   git fetch upstream && git fetch origin
   git switch main && git merge --ff-only upstream/main && git push origin main
   ```

2. Merge `main` into `hearth` through a PR, using a merge commit (not squash
   or rebase) so later syncs stay conflict-free:

   ```bash
   git switch hearth && git pull --ff-only origin hearth
   git switch -c chore/sync-securo-YYYYMMDD
   git merge main
   ```

3. Check the Securo version on every sync, even when the merge did not touch
   `docker-compose.prod.yml`. Take the `version` in `backend/pyproject.toml`
   and compare it with the frontend build arg `VITE_APP_VERSION` and the image
   tags `hearth-backend:<version>-hearth` and `hearth-frontend:<version>-hearth`
   in `docker-compose.prod.yml`. If they differ, set all three to it, update
   the versions in that file's row of the fork-changes table below to match,
   and commit both files, for example as
   `build: tag the production images <version>-hearth`. The app shows
   `VITE_APP_VERSION` as its running version, so a stale value makes it offer
   an update that is already installed. Hearth CI fails the sync PR while they
   differ (`.github/ci/hearth_check_version.py`).

4. Push the branch and open the PR:

   ```bash
   git push -u origin HEAD
   gh pr create --repo iamdhrutipatel/hearth --base hearth --head chore/sync-securo-YYYYMMDD
   ```

5. After the PR merges, the user decides when to back up and rebuild the
   running app:

   ```bash
   docker compose -f docker-compose.prod.yml exec -T db pg_dump -U postgres -Fc securo \
     > ~/hearth-backups/db-before-update-$(date +%Y%m%d-%H%M).dump
   git switch hearth && git pull --ff-only origin hearth
   docker compose -f docker-compose.prod.yml up -d --build
   docker compose -f docker-compose.prod.yml ps
   ```

   The rebuild runs database migrations. Previous images stay tagged by
   version, so a rollback is possible; restoring a backup needs the user's
   approval. Do not run step 5 while the Safety note above is in force.

## Fork changes to Securo files

hearth keeps its edits to Securo's files to these few places so that syncs
merge cleanly. Put new hearth-only content in hearth-only files instead.

| File | hearth change |
| --- | --- |
| `README.md` | Rewritten for Hearth (about 70 lines changed): Hearth name, attribution to Securo, honest "what Hearth adds", build-from-source quickstart, branch model. On a sync, take Securo's README changes only where they affect the feature list or setup text |
| `CONTRIBUTING.md` | Hearth name, an "About This Fork" section, clone URL, branch-from-`hearth` step and a few wording tweaks; the rest is Securo's text |
| `AGENTS.md` | Pointer to this file on the first line |
| `.gitignore` | Local-only ignores appended at the end |
| `docker-compose.prod.yml` | Build the images from source and tag them `hearth-backend:0.28.0-hearth` and `hearth-frontend:0.28.0-hearth`; build the frontend with `VITE_APP_VERSION` `0.28.0`, the version the app shows as running; project name is `hearth` instead of `securo`, so the stack gets its own `hearth_*` volumes |
| `frontend/index.html` | App name `Hearth` in `<title>` and the name meta tags |
| `frontend/public/manifest.json` | `name` and `short_name` are `Hearth` |
| `frontend/src/components/auth-brand-panel.tsx` | Login side panel shows `t('app.name')` instead of the literal `Securo` (one line) |
| `frontend/src/components/command-palette.tsx` | Command palette footer shows `t('app.name')` instead of the literal `Securo` (one line) |
| `frontend/src/locales/*.json` | `app.name` is `Hearth`, and `setup.title` welcomes to Hearth |
| `.github/` | CI, issue and PR template adjustments for this repository (Hearth CI is in the Hearth-only `.github/workflows/hearth-ci.yml`) |

If a sync conflicts on one of these lines, keep Securo's other changes and
reapply the hearth change. If Securo adds a language file, set its `app.name`
and `setup.title` the same way. Hearth-only files are `HEARTH.md`,
`.pr-preparation.yml`, `docs/hearth-branch-workflow.html`,
`.github/workflows/hearth-ci.yml`, `.github/ci/hearth_check_version.py`,
`.github/ci/test_hearth_check_version.py`, `.github/CODEOWNERS` and
`.github/ISSUE_TEMPLATE/config.yml`. A visual summary of the branch model and
the flows above is in `docs/hearth-branch-workflow.html`.

## Safety

- Run `docker compose up`, `build`, `down`, `restart` or `stop`, or any
  `alembic` migration, only when the user asks. Rebuild only from `hearth`.
- Keep the Compose project name `hearth`: it names the `hearth_*` volumes
  that hold all app data (database, attachments and agent knowledge). Never
  set it back to `securo`, which names the old Lovenest app's volumes.
- Never read `.env` values, the live database or `~/hearth-backups/` without
  the user's permission. Never commit them.
- Never change `SECRET_KEY` in `.env`: it encrypts the stored bank connection
  tokens.
- Write account numbers as `XXXX` in commits, PRs and logs.

## Local environment

- Docker Desktop. Shells that don't load `~/.zprofile` need
  `/Applications/Docker.app/Contents/Resources/bin` on `PATH`.
- GitHub access uses HTTPS through `gh auth git-credential`; SSH isn't set up.
