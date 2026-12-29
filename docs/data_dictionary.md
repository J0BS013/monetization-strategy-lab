# Data dictionary and lineage

Authenticated schemas were verified during authorized local ingestion. Observed
counts, versions, hashes and ranges remain in private source profiles. Expected
contracts are config/source_contracts.yml and SPEC section 5. No fields are
invented to fill missing files. Unanticipated columns are retained as strings and
listed in the private profile; they are never silently used in metrics.

Transaction fields: opaque string msno; nullable integer payment_method_id,
payment_plan_days; DECIMAL(18,2) plan_list_price and actual_amount_paid; nullable
0/1 is_auto_renew and is_cancel; transaction_date and membership_expire_date as
DATE. Unknown flag codes map to explicit null and original source remains
immutable. Parser quarantine preserves malformed rows privately, reason, source
hash and ordinal. Unreadable money blocks financial sign-off.

Members: msno, city, bd, gender, registered_via, registration_init_time; codes have
no guessed names. Conflicting tuple snapshots yield unknown dimension values.
Labels: msno,is_churn; stg_labels attaches explicit file/cohort metadata. Published
expiry-cohort months are preserved separately from an unverified as-of cutoff,
which stays NULL. Independent label comparison remains gated; labels do not feed
collections forecasts or proxy construction. Submission files and activity logs
are not ingested.

Bronze provenance: source SHA-256, source version, physical record ordinal,
bronze_key (hash:ordinal), tuple_hash (normalized expected fields), quality flags.
Typed Parquet uses Zstd and year/month partitions. No high-cardinality partitions.

Lineage: stg_transactions -> int_transaction_canonical -> fct_payment joined left
to dim_member/dim_plan -> daily, monthly, pricing_segment and PVM marts.
int_user_state_day -> renewal opportunities -> retention cohorts / first reliable
subscription spell -> Python statsmodels KM. Complete daily collections -> weekly
aggregate -> Python forecasts/evaluation. dbt owns financial definitions. Python
model outputs are stored under mart_forecast, mart_forecast_evaluation and
mart_survival_curve; their schemas and estimator version live in private run files.
