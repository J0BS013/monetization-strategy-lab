# Local runbook (PowerShell and shell)

Use Python 3.12. Tested host: 3.12.10. Bootstrap uv 0.14.0 if absent:

```powershell
python -m pip install uv==0.14.0
python -m uv sync --frozen
python -m uv run python -m monetization.cli preflight
```

`python -m uv` is equivalent to `uv` when the Scripts directory is on PATH.
No Make installation required. Lock includes all transitive dependencies. If
changing a pin, regenerate lock deliberately and rerun tests; never claim latest.

Before real acquisition, use private directories outside OneDrive/sync:

On the implementation host, ignored `config/local_paths.json` already points to
`%LOCALAPPDATA%/MonetizationStrategyLab/data` and `artifacts`; the owner-confirmed
access record was copied there. This file is machine-local and contains no
credentials. Environment variables override it. Other checkouts can use the
following setup. Current authorized execution status is in real_data_execution.md.

```powershell
$env:MSL_DATA_ROOT = Join-Path $env:LOCALAPPDATA 'MonetizationStrategyLab/data'
$env:MSL_ARTIFACT_ROOT = Join-Path $env:LOCALAPPDATA 'MonetizationStrategyLab/artifacts'
New-Item -ItemType Directory -Force -Path $env:MSL_DATA_ROOT | Out-Null
Copy-Item -LiteralPath data/access_record.json -Destination (Join-Path $env:MSL_DATA_ROOT 'access_record.json')
```

Persist these variables in your local shell configuration if desired. `.env` is
not automatically loaded. On POSIX use export MSL_DATA_ROOT=/private/path/data and
export MSL_ARTIFACT_ROOT=/private/path/artifacts. Default workspace paths are
usable for no-data preflight/templates; real acquisition blocks detected sync roots.

Optional private `<data root>/analysis_config.json` overrides recognized keys from
config/default.yml, including verified coverage, currency, threads and memory.
It remains outside Git; unknown keys fail rather than silently taking effect.
Python, dbt and read-only dashboard connections use the same resource settings.
`dbt_threads` controls model concurrency separately; its default is one so large
models do not compete for the same engine memory budget.

An API token is only needed for CLI acquisition. Owner-authenticated downloads
from the official Kaggle website can be imported locally without one. After
source_selection.json and its file/archive hashes validate, preflight recognizes
the local-input gate and can pass with no API credentials. It does not imply that
financial or modeling QA passed. Ingestion's private progress.json files distinguish
conversion, auditing and completion; business records are never logged to stdout.

G0: personally read current official rules, verify eligibility and private purpose,
accept on Kaggle if permitted. The ignored access_record.json needs competition,
owner_confirmed=true, eligibility_confirmed=true, private_educational_use=true,
confirmed_at_utc, rules_url, data_url, limitations; sharing_permitted stays false.
Already confirmed by owner in the implementation session; no reacceptance is
performed by the CLI. Credentials: follow official Kaggle settings and configure
outside repository in ~/.kaggle/kaggle.json or supported environment variables.
Never paste credentials into chat. CLI 1.7.4.5 was checked with --help; competition
listing/download require a positional slug, despite an outdated -c help example.

```powershell
python -m uv run python -m monetization.cli acquire --manifest-only
python -m uv run python -m monetization.cli acquire --confirm-access --file '<exact-authenticated-filename>'
python -m uv run python -m monetization.cli extract '<official-archive-path>' '<private-extraction-directory>'
```

Listing is private under data/manifests. MVP allowlist excludes logs. Page size
200 covers expected small manifest; if provider truncates, stop and inspect locally
before selecting. Never guess current archive availability. Download checks no
overwrite; hash archives and retain immutable originals. Safe extraction allows
only expected CSV members, rejects links/traversal, checks integrity and space.
Nested archives require separate verified manual unpacking; not recursively trusted.

Manual official CSV import uses the same gate. Put CSV under private data/raw;
author data/source_selection.json (ignored), an array with one object per source:

```json
[
  {
    "logical_source": "transactions",
    "filename": "transactions.csv",
    "version": "<verified release identifier>",
    "source_url": "https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data",
    "official_origin_confirmed": true,
    "sha256": "<actual CSV SHA-256>",
    "archive_sha256": "<actual immutable archive SHA-256, if applicable>",
    "retrieved_at_utc": "<actual UTC timestamp>",
    "schema_confirmed": false
  }
]
```

Compute hash locally with Get-FileHash -Algorithm SHA256 (lowercase in JSON).
When archive_sha256 is supplied, archive_filename must name the corresponding
immutable archive under private data/raw; its hash is verified before ingest.
Archive input and extraction destination must both remain under private data/raw.
Map transactions_v2.csv to transactions; members_v3.csv to members; labels to
labels. Base history is required; supplement does not replace base. Ingest first,
inspect private schema/profile/quarantine, set schema_confirmed=true only after
actual verification. No private profile/customer rows should be pasted into AI.
Archive lineage fields document manual chain; authenticity remains owner-attested.

```powershell
python -m uv run python -m monetization.cli ingest
python -m uv run python -m monetization.cli compact
python -m uv run python -m monetization.cli build --as-of YYYY-MM-DD
python -m uv run python -m monetization.cli reconcile
python -m uv run python -m monetization.cli forecast
python -m uv run python -m monetization.cli retention
python -m uv run python -m monetization.cli memo
python -m uv run python -m monetization.cli refresh --as-of YYYY-MM-DD
python -m uv run streamlit run app/Home.py --server.address 127.0.0.1
```

Replace YYYY-MM-DD using verified historical coverage only. Before build set
coverage_start, coverage_end and coverage_verified in config/default.yml based on
official coverage evidence; min/max rows alone do not establish completeness.
The official base/supplement coverage audit now supports the historical example
`refresh --as-of 2017-03-31`; the private coverage configuration must still be
present and verified. Default engine threads=4/RAM=4GB are configurable;
the current host uses one engine thread, one dbt worker and 3GB. Override only
known settings in the private data root's analysis_config.json.
Archive/uncompressed/Parquet/DB/temp disk must be re-budgeted using
actual manifest, not merely the provisional 20GB threshold.

`compact` is optional and only available before the first successful run. It
reduces small-file overhead without changing accepted physical records. Every
column and within-file multiplicity is checked with exact bidirectional EXCEPT
ALL, bounded by ordinal buckets. It preserves the earlier layout under private
data/layout_archive, updates part hashes and records a private proof manifest.
No source rows are removed. The first real-data execution used this step after
resource limits were encountered; see real_data_execution.md for status.

Build creates a STAGED candidate and runs dbt/reconciliation; individual model
commands inspect/mutate that candidate privately. Only refresh executes the full
pipeline and atomically promotes latest.json after all gates. Refresh never
downloads data. Published local runs are immutable; a fresh build is needed for
new standalone work. Failed refresh preserves the last-good pointer and displays
its age plus failure banner. writer.lock enforces one writer; after a crash verify
no writer process exists before removing a stale lock. Databases are run-specific,
so an open Windows read-only database is never overwritten.

Exit codes: 0 completed (may include explicitly insufficient estimator status or
NOT RUN memo template); 2 blocked prerequisites/QA; 1 unexpected internal failure.
Provider output and data rows never appear in public CLI logs. Inspect ignored
private run logs locally. An incomplete ingest directory must be quarantined
before retry; never silently reused. Unparseable money or any unresolved rejects
block financial promotion. Cross-version overlap requires documented resolution;
automatic deduplication is deliberately unavailable.

```powershell
python -m uv run pytest -q
python -m uv run ruff check .
git status --short
git diff --cached --name-only
```

Tests use authored fixtures and temporary directories only. CI configuration is
written locally, not run remotely; no upload/cache of private artifacts. Do not
stage data, artifacts, credentials, results or databases. No git push or remote
creation is part of this runbook.

Completed private real-data evidence is in the configured artifact root:
real_data_delivery.md, acceptance.json, repeat_status.json, local_checks.json and
ui_smoke.json. The latest successful run contains the executive memo and model
outputs. Earlier failed run logs remain historical evidence, not current status.

During this execution, one failed build was recovered with the pinned dbt CLI's
official `retry`, using that run's original private profile, target and log paths.
It retried failed/skipped nodes after the integrity-test memory fix. Input/config
fingerprints were reverified first; combined original/retry node statuses,
independent reconciliation, statistical gates and memo all passed before normal
promotion. The private recovery record preserves the original failure and exact
fix commit. Routine `refresh` still creates a fresh isolated run; do not manually
point latest.json at an incomplete or failed database.
