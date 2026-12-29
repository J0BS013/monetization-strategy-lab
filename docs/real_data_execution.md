# Authorized local data execution

This document records execution status without disclosing competition-derived
business values. Detailed source counts, profiles, QA, estimates and findings stay
under the configured private data/artifact roots, outside Git and OneDrive.

The owner personally signed in to Kaggle and accepted the competition terms in
the live website. Official download access was then verified. Browser downloads
obtained the base and v2 transactions, members_v3, train and train_v2 archives,
plus the official Scala labeling reference. Activity logs and submission templates
were not downloaded. The files are local; no competition submission, remote
repository, push, publication or data distribution occurs.

Acquisition evidence is private: browser_acquisition.json records exact filenames,
bytes, hashes, original URL, retrieval method/time and archive members. Original
preserved archives are read-only. The two v2 archives use nested official paths;
the extraction path and leaf CSV hash are recorded rather than treated as a new
source. Typed source selections require official origin, hashes and observed
schema. Manual official files now satisfy preflight without an API token.

Official documentation identifies the monetary fields as NTD. The application
continues to use the generic SMU label and explicitly identifies its underlying
currency, without conversion. Private analysis_config.json overrides only known
configuration keys; it stores verified coverage and host-specific resource caps.
Both dbt and Python/dashboard DuckDB connections respect those caps.

The official Scala reference uses renewal gaps strictly below 30 days, and applies
particular cancellation and within-day ordering rules. The project retains its
separately named conservative operational proxy, inclusive through +30, and flags
ambiguous history. It does not claim exact competition-label replication.

Execution progresses through ingestion/source audit, dbt, independent exact
financial reconciliation, forecasts/retention, private memo, repeat refresh and
dashboard smoke. A phase failure blocks promotion; the private run report is the
authority for whether real-data acceptance passed. The initial delivery report
describes the earlier code-only milestone and must not be mistaken for results
from this execution. No business finding is represented by test fixtures.

The first full dbt attempt exposed an adapter interaction under real spilling:
per-cursor SET temp_directory fails after the directory has been used. Global
DuckDB options are now supplied through dbt-duckdb config_options at connection
creation. The failed candidate remains private and was not promoted.

Renewal opportunities use ordered windows and the first unreliable-history date
instead of an expanding inequality self-join. Non-cancel expiration shortening is
also treated as unknown and excluded from reliable first-spell survival. Boundary,
cancellation and shortening fixtures verify these conservative decisions.
