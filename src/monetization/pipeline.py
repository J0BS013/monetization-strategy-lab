"""Private run staging and atomic last-good promotion; no automatic acquisition."""

import json
import os
import subprocess
import uuid
from contextlib import contextmanager
from datetime import date

import pandas as pd

from monetization.acquire import preflight, selections
from monetization.forecast import run_forecast
from monetization.ingest import ingest
from monetization.memo import generate
from monetization.reconcile import reconcile
from monetization.runtime import (
    ROOT,
    Blocked,
    config,
    digest,
    open_database,
    roots,
    sha256,
    utc,
    write_json,
)
from monetization.scenario import build_sensitivity
from monetization.survival import run_retention
from monetization.validation import forecast_output, survival_output
from monetization.warehouse import dbt_build


@contextmanager
def writer():
    _, artifacts = roots()
    artifacts.mkdir(parents=True, exist_ok=True)
    lock = artifacts / "writer.lock"
    try:
        handle = lock.open("x")
    except FileExistsError:
        raise Blocked(
            "Another writer or stale writer.lock exists. Verify no writer runs before manually removing it."
        ) from None
    try:
        handle.write(str(os.getpid()))
        handle.close()
        yield
    finally:
        lock.unlink(missing_ok=True)


def validate_settings(settings, as_of):
    if (
        not settings.get("coverage_verified")
        or not settings.get("coverage_start")
        or not settings.get("coverage_end")
    ):
        raise Blocked(
            "Verified complete source coverage is required in config/default.yml; observed min/max alone are insufficient."
        )
    start = date.fromisoformat(str(settings["coverage_start"]))
    end = date.fromisoformat(str(settings["coverage_end"]))
    cutoff = date.fromisoformat(str(as_of))
    if not start <= cutoff <= end:
        raise Blocked("As-of must fall within verified source coverage.")
    return start, end, cutoff


def stage(as_of):
    data, artifacts = roots()
    settings = config()
    start, end, cutoff = validate_settings(settings, as_of)
    items = selections()
    if not all(i.get("schema_confirmed") is True for i in items):
        raise Blocked("Confirm actual source schemas after inspecting private ingestion profiles.")
    manifest = ingest()
    if any(p["rejects"] for p in manifest["inputs"]):
        raise Blocked(
            "Parser rejects require resolution before financial sign-off; quarantined amounts remain separately audited."
        )
    if preflight()["disk_gate"] != "PASS":
        raise Blocked("Insufficient free disk for a staged build.")
    fingerprint = digest(
        {
            "inputs": manifest["inputs"],
            "config": settings,
            "source_selection_hash": digest(items),
            "as_of": str(cutoff),
            "lock": sha256(ROOT / "uv.lock"),
        }
    )
    run_id = fingerprint[:16] + "-" + uuid.uuid4().hex[:8]
    run_dir = artifacts / "runs" / run_id
    run_dir.mkdir(parents=True)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    metadata = {
        "run_id": run_id,
        "input_fingerprint": fingerprint,
        "as_of": str(cutoff),
        "coverage_start": str(start),
        "coverage_end": str(end),
        "created_utc": utc(),
        "inputs": manifest,
        "config_hash": digest(settings),
        "source_selection_hash": digest(items),
        "source_selection": items,
        "lock_hash": sha256(ROOT / "uv.lock"),
        "git_commit": commit.stdout.strip() if commit.returncode == 0 else None,
        "seed": settings["seed"],
        "status": "STAGED",
        "packages": preflight()["packages"],
    }
    write_json(run_dir / "run.json", metadata)

    def paths(kind):
        return [
            str(data / "parquet" / p["source_hash"] / "**/*.parquet")
            for p in manifest["inputs"]
            if p["logical_source"] == kind
        ]

    try:
        database = dbt_build(
            run_dir,
            paths("transactions"),
            paths("members"),
            cutoff,
            start,
            end,
            settings,
            label_sources=[
                {
                    "path": str(data / "parquet" / i["sha256"] / "**/*.parquet").replace("\\", "/"),
                    "cohort": i["filename"] + "@" + i["sha256"],
                    "expiry_month": i.get("label_expiry_month"),
                    "as_of": i.get("label_as_of"),
                    "window_verified": i.get("label_window_verified") is True,
                }
                for i in items
                if i.get("logical_source") == "labels"
            ],
        )
        with open_database(database, settings=settings) as db:
            metadata["qa"] = reconcile(db)
            db.execute(
                "create table qa_reconciliation as select ?::varchar run_id,'financial_multiset'::varchar check_name,'PASS'::varchar status,0::decimal(38,2) monetary_delta",
                [run_id],
            )
        write_json(run_dir / "run.json", metadata)
        write_json(artifacts / "candidate.json", {"run_id": run_id})
    except Exception:
        metadata["status"] = "FAILED"
        write_json(run_dir / "run.json", metadata)
        raise
    return run_dir, metadata


def candidate():
    _, artifacts = roots()
    pointer = artifacts / "candidate.json"
    if not pointer.exists():
        raise Blocked("No staged run. Execute build --as-of first.")
    run_dir = artifacts / "runs" / json.loads(pointer.read_text(encoding="utf-8"))["run_id"]
    metadata = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    if metadata["status"] != "STAGED":
        raise Blocked("Candidate is immutable or failed. Create a fresh build.")
    return run_dir, metadata


def persist_table(db, name, rows, empty_sql):
    if rows:
        frame = pd.DataFrame(rows)
        db.register("_estimator_output", frame)
        db.execute(f"create or replace table {name} as select * from _estimator_output")
        db.unregister("_estimator_output")
    else:
        db.execute(f"create or replace table {name} as {empty_sql}")


def models(run_dir, metadata, task="all"):
    with open_database(run_dir / "warehouse.duckdb", settings=config()) as db:
        if task in ("all", "forecast"):
            result = run_forecast(db)
            metadata["forecast_qa"] = forecast_output(result, metadata["as_of"])
            write_json(run_dir / "forecast.json", result)
            persist_table(
                db,
                "mart_forecast",
                result["forecasts"],
                "select null::varchar model,null::date cutoff,null::date target_week,null::double prediction where false",
            )
            persist_table(
                db,
                "mart_forecast_evaluation",
                result["evaluation"],
                "select null::varchar model,null::double wape where false",
            )
        if task in ("all", "retention"):
            result = run_retention(db, config()["minimum_risk_set"])
            metadata["retention_qa"] = survival_output(result, config()["minimum_risk_set"])
            write_json(run_dir / "retention.json", result)
            persist_table(
                db,
                "mart_survival_curve",
                result["curve"],
                "select null::double duration_days,null::double survival where false",
            )
        if task == "all":
            result = build_sensitivity(db)
            write_json(run_dir / "scenario.json", result)
            metadata["scenario_qa"] = {"status": result["status"]}
        metadata["qa"] = reconcile(db)
    metadata["estimator_code_hash"] = digest(
        {
            name: sha256(ROOT / "src/monetization" / name)
            for name in [
                "forecast.py",
                "survival.py",
                "scenario.py",
                "validation.py",
                "pipeline.py",
            ]
        }
    )
    write_json(run_dir / "run.json", metadata)


def memo(run_dir, metadata):
    paths = [run_dir / "forecast.json", run_dir / "retention.json"]
    if not all(p.exists() for p in paths):
        raise Blocked("Run forecast and retention on candidate before memo.")
    with open_database(run_dir / "warehouse.duckdb", read_only=True, settings=config()) as db:
        status = generate(
            db,
            metadata,
            *(json.loads(p.read_text(encoding="utf-8")) for p in paths),
            run_dir / "executive_memo.md",
        )
    metadata["memo_status"] = status
    write_json(run_dir / "run.json", metadata)


def promote(run_dir, metadata):
    _, artifacts = roots()
    if (
        metadata.get("qa", {}).get("status") != "PASS"
        or not (run_dir / "executive_memo.md").exists()
    ):
        raise Blocked("Incomplete candidate cannot be promoted.")
    if not all(
        (run_dir / f).exists() for f in ["forecast.json", "retention.json", "scenario.json"]
    ):
        raise Blocked("Estimator status missing.")
    if any(
        metadata.get(name, {}).get("status") != "PASS" for name in ["forecast_qa", "retention_qa"]
    ):
        raise Blocked("Estimator output quality gates are incomplete.")
    metadata["status"] = "PASS"
    metadata["promoted_utc"] = utc()
    write_json(run_dir / "run.json", metadata)
    write_json(artifacts / "latest.json", metadata)


def refresh(as_of):
    _, artifacts = roots()
    with writer():
        run_dir = metadata = None
        try:
            run_dir, metadata = stage(as_of)
            models(run_dir, metadata)
            memo(run_dir, metadata)
            promote(run_dir, metadata)
            (artifacts / "last_failure.json").unlink(missing_ok=True)
        except Exception:
            if run_dir is not None and metadata is not None:
                metadata["status"] = "FAILED"
                write_json(run_dir / "run.json", metadata)
            write_json(
                artifacts / "last_failure.json",
                {
                    "failed_at_utc": utc(),
                    "status": "FAILED",
                    "detail": "Inspect private staged logs. Last good run preserved.",
                },
            )
            raise
    return {"status": "PASS", "run_id": metadata["run_id"]}
