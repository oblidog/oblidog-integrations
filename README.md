# oblidog-integrations

[![Dependabot Updates](https://github.com/oblidog/oblidog-integrations/actions/workflows/dependabot/dependabot-updates/badge.svg)](https://github.com/oblidog/oblidog-integrations/actions/workflows/dependabot/dependabot-updates)
[![CI](https://github.com/oblidog/oblidog-integrations/actions/workflows/ci.yml/badge.svg)](https://github.com/oblidog/oblidog-integrations/actions/workflows/ci.yml)
[![Publish container image](https://github.com/oblidog/oblidog-integrations/actions/workflows/publish-images.yml/badge.svg)](https://github.com/oblidog/oblidog-integrations/actions/workflows/publish-images.yml)

Batch and one-shot integrations for Oblidog.

The repository is a monorepo for integrations that run periodically, fetch data from an external provider, synchronize it through `oblidog-client`, and exit. Long-running services such as mail ingestion should live separately.

## Structure

```text
src/oblidog_integrations/
├── cli.py
└── integrations/
    └── demo/
        ├── provider.py
        └── sync.py
```

Each integration owns its provider-specific code and exposes a parameterless
`run()` function returning whether it detected a meaningful change. The central
CLI dispatches integrations through the shared lifecycle reporter.

## Development

Python 3.12 and `uv` are used for dependency management.

`oblidog-client 0.4.1` is resolved from PyPI. Its API key is scoped to exactly
one integration and Oblidog category.

```bash
uv sync
uv run ruff check .
uv run pytest
```

The same common commands are available through `make`:

```bash
make sync
make check
make run-ekartoteka
make print-ekartoteka-schema
make run-iprzedszkole
make print-iprzedszkole-schema
```

### Register the category data schema

With Ledger v0.27.0 or later, run setup once for each category and connection
key:

```bash
make register-ekartoteka-schema
make register-iprzedszkole-schema
make register-nju-schema SCHEMA_ENV_FILE=.env.nju.account-one
make register-nju-schema SCHEMA_ENV_FILE=.env.nju.account-two
```

By default, each target reads `.env.ekartoteka`, `.env.iprzedszkole` or
`.env.nju`, respectively. Use `SCHEMA_ENV_FILE` to select a different account file.
The targets load `OBLIDOG_URL` and `OBLIDOG_API_KEY` from that file, even if your
shell has exported values for another account.

An identical registration returns the active schema version. If that version
differs from the importer's schema, the command exits nonzero and points to
the category's **Custom fields**. Scheduled runs continue to use their normal
sync command. You can also use `make print-ekartoteka-schema`,
`make print-iprzedszkole-schema` or `make print-nju-schema` and import the JSON
manually in Ledger.

### Propose an update to an active schema

Use this when upgrading an importer whose JSON Schema changed:

```bash
make propose-ekartoteka-schema
make propose-iprzedszkole-schema
make propose-nju-schema SCHEMA_ENV_FILE=.env.nju.account-one
make propose-nju-schema SCHEMA_ENV_FILE=.env.nju.account-two
```

The command reads the active version and submits a proposal for that version.
Review the differences and approve the proposal in the category's **Custom
fields** in Ledger. For an incompatible update, pause the old runner before
approval and start the updated runner after activation. If the active version
changes during submission, review the new active schema before rerunning the
command.

Submitting the active definition clears an outstanding proposal from the
same integration. If there is no outstanding proposal from that integration,
the command reports that the definition already matches. For a category with
no active schema, run the registration command first.

Before running e-Kartoteka for the first time, prepare its local configuration:

```bash
cp .env.ekartoteka.example .env.ekartoteka
```

Set `EKARTOTEKA_USERNAME`, `EKARTOTEKA_PASSWORD`, `OBLIDOG_URL`, and
`OBLIDOG_API_KEY` in that file. Running
`make run-ekartoteka` prints and creates a category-data observation containing
the e-Kartoteka settlement snapshot.

Before running iPrzedszkole, prepare its local configuration:

```bash
cp .env.iprzedszkole.example .env.iprzedszkole
```

Set `IPRZEDSZKOLE_KINDERGARTEN`, `IPRZEDSZKOLE_LOGIN`,
`IPRZEDSZKOLE_PASSWORD`, `OBLIDOG_URL`, and `OBLIDOG_API_KEY`.
Każde uruchomienie
eksportuje snapshot należności i aktualizuje komponenty opłaty stałej,
wyżywienia i opłat dodatkowych dla obligation bieżącego miesiąca.

Logs use a readable console format by default. Set `OBLIDOG_LOG_FORMAT=json`
to emit one JSON object per log event for systemd or a log collector.

Run the proof-of-concept integration with:

```bash
OBLIDOG_URL=https://oblidog.example.com \
OBLIDOG_API_KEY=... \
uv run oblidog-integrations demo
```

Optional demo provider values:

```text
DEMO_AMOUNT=42.00
DEMO_INVOICE_NUMBER=DEMO-001
```

The demo integration expects exactly one matching obligation for the current month. It updates its amount, appends an import note, and marks it ready.

## Docker

A single, non-root production image contains all batch integrations. The
integration name is passed as the container argument. Builds use the locked
dependencies in `uv.lock`; `.env` files and credentials are excluded from the
build context.

```bash
docker build -t oblidog-integrations:local .
docker run --rm oblidog-integrations:local --help
```

The published image is `ghcr.io/oblidog/oblidog-integrations:vX.Y.Z`. Only
immutable release tags are published—there is no `latest`, `main`, or `edge`
tag. Do not deploy until the selected tag appears in [GitHub
Releases](https://github.com/oblidog/oblidog-integrations/releases) and the
release's image-publication workflow has completed.

## Host deployment

The recommended small-host deployment uses Docker Compose only for one-shot
containers and the host's cron daemon for scheduling. No integration container
needs to stay running between jobs.

The production Compose file defines four independent services:

- `ekartoteka`
- `iprzedszkole`
- `nju-account-one`
- `nju-account-two`

Each NJU account gets its own credentials, Oblidog category, and state volume.
All services use the same immutable application image.

With the account files in place, register each category from the deployment
directory:

```bash
docker compose run --rm --entrypoint oblidog-integrations ekartoteka ekartoteka --register-schema
docker compose run --rm --entrypoint oblidog-integrations iprzedszkole iprzedszkole --register-schema
docker compose run --rm --entrypoint oblidog-integrations nju-account-one nju --register-schema
docker compose run --rm --entrypoint oblidog-integrations nju-account-two nju --register-schema
```

To propose an update for a deployed service, use its existing account file
through Compose and pass `--propose-schema`. For example:

```bash
docker compose run --rm --entrypoint oblidog-integrations nju-account-two nju --propose-schema
```



### Install deployment files

The host needs Docker Engine with the Compose plugin and `curl`. Choose an
existing release tag and download `install.sh` from that same tag:

```bash
export OBLIDOG_INTEGRATIONS_VERSION=vX.Y.Z
curl -fsSLO \
  "https://raw.githubusercontent.com/oblidog/oblidog-integrations/${OBLIDOG_INTEGRATIONS_VERSION}/install.sh"
sh install.sh "$OBLIDOG_INTEGRATIONS_VERSION" "$HOME/oblidog-integrations"
```

The installer downloads the matching `compose.yaml` and environment examples,
then creates the local files below if they do not already exist:

```text
~/oblidog-integrations/
├── compose.yaml
├── .env
├── .env.deploy.example
├── .env.ekartoteka
├── .env.ekartoteka.example
├── .env.iprzedszkole
├── .env.iprzedszkole.example
├── .env.nju.account-one
├── .env.nju.account-two
└── .env.nju.example
```

Existing `.env` and credential files are never overwritten, so the installer
can also be used to refresh deployment templates for a newer release.

Edit `.env.ekartoteka`, `.env.iprzedszkole`, `.env.nju.account-one`, and
`.env.nju.account-two` with the real credentials and category-scoped
integration API keys. Create each integration in Ledger before enabling its
runner. Use a distinct `NJU_ACCOUNT_NAME` and `OBLIDOG_API_KEY` for each NJU
account.

### Lifecycle reporting

Each adapter uses its category-scoped `OBLIDOG_API_KEY` to read the typed
authenticated integration context and starts one run before its Ledger writes.
A successful adapter reports `success` with one of three change signals:
`true`, `false`, or `null` when it cannot reliably decide. Provider or
synchronization exceptions are reported by the SDK as sanitized failures and
still make the container exit nonzero. Detailed local tracebacks are retained,
while configured API keys, passwords, tokens, and secrets are redacted from
structured logs.

If GHCR requires authentication, log in before pulling:

```bash
docker login ghcr.io
```

Validate, pull, and manually test every job:

```bash
cd "$HOME/oblidog-integrations"
docker compose config --quiet
docker compose pull
docker compose run --rm ekartoteka
docker compose run --rm iprzedszkole
docker compose run --rm nju-account-one
docker compose run --rm nju-account-two
```

### Schedule with cron

Install the jobs in the crontab of the user that is allowed to run Docker:

```bash
mkdir -p "$HOME/.local/state/oblidog-integrations"
crontab -e
```

A suitable schedule for a small Raspberry Pi host is:

```cron
0 9 * * * cd "$HOME/oblidog-integrations" && /usr/bin/docker compose run --rm ekartoteka >> "$HOME/.local/state/oblidog-integrations/ekartoteka.log" 2>&1
5 9 * * * cd "$HOME/oblidog-integrations" && /usr/bin/docker compose run --rm iprzedszkole >> "$HOME/.local/state/oblidog-integrations/iprzedszkole.log" 2>&1
10 9 * * * cd "$HOME/oblidog-integrations" && /usr/bin/docker compose run --rm nju-account-one >> "$HOME/.local/state/oblidog-integrations/nju-account-one.log" 2>&1
20 9 * * * cd "$HOME/oblidog-integrations" && /usr/bin/docker compose run --rm nju-account-two >> "$HOME/.local/state/oblidog-integrations/nju-account-two.log" 2>&1
```

The stagger keeps the integrations from competing for CPU and memory and leaves
time before Ledger's 09:30 daily system run. Adjust the paths and times to the
host as needed.

Each invocation creates a temporary container, runs the integration, writes its
result to stdout/stderr, and removes the container when it exits. The named
state volumes are retained. The `oblidog-scheduled-run` wrapper provides a
non-blocking `flock`, so a second invocation of the same service is skipped if
the previous run is still active.

Cron does not replay jobs missed while the host was powered off. For hosts that
need catch-up behavior after downtime, use a systemd timer instead.

### Upgrade and rollback

To deploy another release, download that release's installer and run it against
the existing target directory:

```bash
export OBLIDOG_INTEGRATIONS_VERSION=vX.Y.Z
curl -fsSLO \
  "https://raw.githubusercontent.com/oblidog/oblidog-integrations/${OBLIDOG_INTEGRATIONS_VERSION}/install.sh"
sh install.sh "$OBLIDOG_INTEGRATIONS_VERSION" "$HOME/oblidog-integrations"
```

The installer preserves credentials and an existing `.env`. Update
`OBLIDOG_INTEGRATIONS_VERSION` in `~/oblidog-integrations/.env` to the new
immutable release tag, then pull it:

```bash
cd "$HOME/oblidog-integrations"
docker compose config --quiet
docker compose pull
```

There are no persistent application containers to recreate. The next cron run
uses the new image. Rollback is the same operation with an earlier release tag.

### NJU Mobile accounts

The `nju` integration reads invoices from one NJU Mobile account and uses only
invoices whose portal period matches the current `MM.RRRR`. It sums their full
amounts, updates the one matching current-month Oblidog obligation, and marks
it `ready` when any invoice is unpaid or `paid` when all are settled. Repeated
runs with unchanged data are no-ops for obligations already in the target
state. If an amount, due date, or paid state changes after `ready`/`paid`, the
integration deliberately reopens the obligation, updates it, then applies the
required `ready` and optional `paid` transitions.

Run every account in a separate one-shot Compose service with a separate
credential file and Oblidog category. The default deployment contains two NJU
account services. Give every account its own Ledger integration, category, and
`OBLIDOG_API_KEY`, so runs and health are tracked independently. Create
additional services and state volumes if more accounts are needed.

## Releases

Releases use Conventional Commits and a reviewable release PR:

- `fix:` and `perf:` prepare a patch release;
- `feat:` prepares a minor release;
- `BREAKING CHANGE:` in the footer or `!` after the type prepares a major release.

Documentation, test, CI, and ordinary chore commits do not create a release.
On a qualifying push to `main`, Commitizen updates `pyproject.toml`, `uv.lock`,
and `CHANGELOG.md` on a `release/vX.Y.Z` branch and creates (or reuses) a
`bump: version X.Y.Z` PR. Merge that PR after CI approval. The finalizer then
creates the annotated tag and a draft GitHub Release containing the matching
section from `CHANGELOG.md`. Review and publish that draft to start the
multi-platform GHCR image publication.

The first release is intentional and manual: run **Bootstrap initial release**
from the Actions tab on `main` with `release_tag=v0.1.0`. It validates the
project version, creates the annotated tag and GitHub Release, then publishes
the initial image. Subsequent releases use the release-PR flow above.

Generate a local changelog or inspect the next version with:

```bash
uv run cz version -p
uv run cz bump --dry-run --yes --get-next
```

For a direct local invocation with credentials, use:

```bash
docker run --rm \
  --env-file demo.env \
  oblidog-integrations:local demo
```

### Provider retries

Transient provider failures receive at most three attempts with exponential
backoff (2 and 4 seconds plus 0–1 second of random jitter). e-Kartoteka retries
individual JSON requests; NJU restarts login with a fresh cookie session after
network errors or a missing session token. Timeouts, connection failures, DNS
errors, interrupted response bodies (`IncompleteRead`) and HTTP 5xx are retryable. HTTP 4xx, rejected credentials, certificate
errors and invalid provider data fail immediately. NJU invoice parsing and
Oblidog writes are outside the retry boundary. The final failure still reaches
the existing run reporting, and the daily scheduler continues other integrations.

Each retry logs `request_retry` with integration, operation, next attempt,
maximum attempts, wrapper and source error types, HTTP status (when available),
and delay. Request bodies, credentials and URLs are
not included. Existing 30-second request timeouts remain in effect.

### iPrzedszkole obligation updates

A positive monthly `summary_to_pay` populates `current_amount` for obligations in
`draft` or `collecting_data`, then marks them `ready`. The issue date is the local
Warsaw detection date capped at the due date for late runs, as a fallback when
the provider does not expose a publication date. The due date is the month's tenth, moved
back to the previous working day across weekends and Polish public holidays.
Zero or negative balances do not clear historical amounts, and other lifecycle
states are left unchanged. Obligation synchronization runs even when the category
snapshot and components have not changed, allowing previously imported charges
to populate pending obligations after upgrading.

If the annual report has no record for the current month, iPrzedszkole finishes
successfully without writing snapshots, components or obligations. Previous-month
balances are never reused for the current month.

### Development checks

Run `uv sync --locked` and `make check` before opening a pull request. The same
checks run in CI: Ruff lint, Ruff formatting, `ty check --error-on-warning`, and
pytest. Individual targets are `make lint`, `make format-check`, `make typecheck`,
and `make test`; `make format` applies formatting.

Ruff enforces import sorting, modern Python syntax, bugbear checks, comprehension
and simplification rules, Ruff-specific diagnostics and explicit suppression
codes, alongside its default error checks. En dashes are allowed for real portal
text in fixtures. ty checks production code (`src`) and maintenance scripts
(`scripts`) against Python 3.12; test doubles are covered by lint and pytest.
Both tools are development dependencies pinned through `uv.lock`.

### Run logging

Scheduler events use the same structlog configuration as integrations, including
`OBLIDOG_LOG_FORMAT=console` (default) or `json`. Timestamps are UTC throughout,
while business dates continue to use the integration's business timezone.
`integration_run_started` confirms that entering the Ledger SDK run succeeded
and its category context is available; scheduler start only confirms the process
was launched. Providers may authenticate before the Ledger run begins.

Failures produce one `integration_run_failed` event with the error type and
redacted message. Typical network failures (including wrapped timeouts, HTTP
errors and interrupted responses) omit tracebacks. Invalid payloads, parsing
failures and code errors retain tracebacks by default. Set
`OBLIDOG_LOG_TRACEBACKS=1` to include tracebacks for network failures as well.
The scheduler still records the final exit status and duration, and nonzero exit
codes are preserved. Locking and signal handling are unchanged.

### Preparing releases

Merge product changes into `main` and keep the automated `release/next` PR open.
Each preparation rebuilds its version bump and changelog from current `main` and
updates the same PR, including its title if the next version changes. Do not
manually edit this automation-owned branch; updates use force-with-lease.
Use the **Prepare release** manual action on `main` to refresh it on demand.
After creating/updating the new PR, the workflow closes older bot-created
`release/v*` PRs without deleting their branches. Human-created PRs are untouched.
Merge `release/next` only when ready to release. Finalization reads the version
and creates the tag from the exact release merge commit, then creates a draft
GitHub Release. Publish the draft to trigger image publication.
