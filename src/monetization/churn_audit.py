"""Compare the published proxy with official labels on observable opportunities."""

from datetime import date, timedelta

from monetization.runtime import (
    Blocked,
    access,
    current,
    open_database,
    private_storage,
    roots,
    utc,
    write_json,
)

SOURCES = [
    "https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data",
    "https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/discussion/40316",
    "https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/discussion/43622",
]
COHORTS = {"train.csv": date(2017, 2, 1), "train_v2.csv": date(2017, 3, 1)}

COMPARISON = """
with labels as (
 select msno, is_churn from stg_labels where source_hash = ?
), anchor_state as (
 select s.msno, arg_max(struct_pack(expiry := s.expiry, ambiguous := s.ambiguous,
                                    is_cancel := s.is_cancel), s.transaction_date) state
 from int_user_state_day s semi join labels using(msno)
 where s.transaction_date <= ?
 group by s.msno
), candidates as (
 select f.msno, arg_max(struct_pack(expiry := f.expiry, outcome := f.outcome,
              day_30_extension := coalesce(f.valid_extension and f.next_decision_day = f.deadline,false)),
              f.transaction_date) opportunity
 from fct_renewal_opportunity f semi join labels using(msno)
 where f.expiry_cohort = ? and f.transaction_date <= ?
 group by f.msno
), classified as (
 select l.is_churn,
 case when a.msno is null then 'no_history_at_anchor'
      when a.state.ambiguous or a.state.expiry is null or a.state.is_cancel is distinct from 0
        then 'unreliable_anchor'
      when date_trunc('month', a.state.expiry) <> ? then 'different_expiry_month'
      when c.msno is null or c.opportunity.expiry <> a.state.expiry then 'no_matching_opportunity'
      else c.opportunity.outcome end as status,
 coalesce(c.opportunity.day_30_extension,false) as day_30_extension
 from labels l left join anchor_state a using(msno) left join candidates c using(msno)
)
select is_churn, status, day_30_extension, count(*) from classified group by all
order by all
"""


def summarize(rows, expected_count):
    counts = {
        name: 0 for name in ("true_positive", "true_negative", "false_positive", "false_negative")
    }
    exclusions = {}
    boundary = {"matched_extensions_on_day_30": 0, "official_churn_on_day_30": 0}
    for label, status, day_30, count in rows:
        if status not in ("renewed", "churned"):
            exclusions[status] = exclusions.get(status, 0) + count
            continue
        proxy_churn = status == "churned"
        outcome = "true" if proxy_churn == bool(label) else "false"
        direction = "positive" if proxy_churn else "negative"
        counts[f"{outcome}_{direction}"] += count
        if day_30 and not proxy_churn:
            boundary["matched_extensions_on_day_30"] += count
            if label:
                boundary["official_churn_on_day_30"] += count
    matched = sum(counts.values())
    if matched + sum(exclusions.values()) != expected_count or not expected_count:
        raise Blocked("Label audit count reconciliation failed.")
    return {
        "official_labels": expected_count,
        "comparable": matched,
        "coverage": matched / expected_count,
        "agreement": (counts["true_positive"] + counts["true_negative"]) / matched
        if matched
        else None,
        "disagreements": counts["false_positive"] + counts["false_negative"],
        "confusion_matrix": counts,
        "excluded": exclusions,
        "day_30": boundary,
    }


def audit():
    access()
    private_storage()
    run_dir, run = current()
    report = {
        "status": "DIAGNOSTIC",
        "run_id": run["run_id"],
        "created_utc": utc(),
        "exact_validation": "NOT RUN: production label cutoff not confirmed for the released files",
        "sources": SOURCES,
        "observed_through": min(run["as_of"], run["coverage_end"]),
        "method": "Use the prior month end as a diagnostic eligibility anchor, consistent with the released February example. Match the last observed state to the existing proxy opportunity and compare only resolved, mature outcomes. A match is not evidence of identical official cohort selection.",
        "cohorts": {},
    }
    with open_database(run_dir / "warehouse.duckdb", read_only=True) as db:
        for filename, month in COHORTS.items():
            source = next(
                (
                    p
                    for p in run["inputs"]["inputs"]
                    if p["filename"] == filename and p["logical_source"] == "labels"
                ),
                None,
            )
            if not source:
                raise Blocked("Both official label files must be staged in the successful run.")
            source_hash = source["source_hash"]
            integrity = db.execute(
                """select count(*), count(distinct msno), count(*) filter (
                     where is_churn is null or is_churn not in (0,1)
                     or cohort_expiry_month is distinct from ?)
                   from stg_labels where source_hash = ?""",
                [month, source_hash],
            ).fetchone()
            if integrity != (source["accepted"], source["accepted"], 0):
                raise Blocked("Staged labels do not match the successful run manifest.")
            anchor = month - timedelta(days=1)
            if str(anchor) >= report["observed_through"] or str(anchor) < run["coverage_start"]:
                raise Blocked("The published transaction window does not support the label audit.")
            rows = db.execute(COMPARISON, [source_hash, anchor, month, anchor, month]).fetchall()
            report["cohorts"][filename] = {
                "expiry_month": str(month),
                "diagnostic_anchor": str(anchor),
                "label_source_hash": source_hash,
                **summarize(rows, source["accepted"]),
            }
    write_json(roots()[1] / "churn_label_audit.json", report)
    return {"status": report["status"], "exact_validation": report["exact_validation"]}
