import json
from pathlib import Path

import duckdb
import pytest
from streamlit.testing.v1 import AppTest

from monetization import pipeline
from monetization.ingest import convert
from monetization.runtime import ROOT, Blocked


def test_repeatability_last_good_and_loaded_pages(tmp_path, monkeypatch):
    # All sources here are fictional test cases, never an official acquisition.
    data, artifacts = tmp_path / "data", tmp_path / "artifacts"
    monkeypatch.setenv("MSL_DATA_ROOT", str(data))
    monkeypatch.setenv("MSL_ARTIFACT_ROOT", str(artifacts))
    source = Path(__file__).parents[1] / "fixtures/transactions.csv"
    from monetization.runtime import sha256

    profile = convert(source, "transactions", data / "parquet" / sha256(source), "TEST ONLY")
    profile["version"] = "TEST ONLY"
    monkeypatch.setattr(pipeline, "selections", lambda: [{"schema_confirmed": True}])
    monkeypatch.setattr(pipeline, "ingest", lambda: {"inputs": [profile]})
    settings = {
        "coverage_verified": True,
        "coverage_start": "2020-01-01",
        "coverage_end": "2020-02-29",
        "threads": 2,
        "memory_limit": "1GB",
        "seed": 1729,
        "minimum_risk_set": 50,
    }
    monkeypatch.setattr(pipeline, "config", lambda: settings)
    monkeypatch.setattr(pipeline, "preflight", lambda: {"disk_gate": "PASS", "packages": {}})
    first = pipeline.refresh("2020-02-29")
    with duckdb.connect(
        str(artifacts / "runs" / first["run_id"] / "warehouse.duckdb"), read_only=True
    ) as db:
        original = db.execute("select * from mart_monthly_kpis order by 1").fetchall()
    second = pipeline.refresh("2020-02-29")
    with duckdb.connect(
        str(artifacts / "runs" / second["run_id"] / "warehouse.duckdb"), read_only=True
    ) as db:
        assert original == db.execute("select * from mart_monthly_kpis order by 1").fetchall()
    # Fixtures are rendered ONLY inside automated tests, not a running dashboard.
    for page in [ROOT / "app/Home.py", *sorted((ROOT / "app/pages").glob("*.py"))]:
        app = AppTest.from_file(str(page)).run(timeout=20)
        assert not app.exception, page.name
        if page.name == "Home.py":
            next(
                widget for widget in app.multiselect if widget.label == "Payment method"
            ).set_value(["2"])
            app.run(timeout=20)
            assert not app.exception
            assert (
                next(metric for metric in app.metric if metric.label == "Price realization").value
                == "Unavailable"
            )
            next(button for button in app.button if button.label == "02 · Pricing").click()
            app.run(timeout=20)
            assert not app.exception
            assert app.title[0].value == "Pricing Intelligence"
            assert next(
                widget for widget in app.multiselect if widget.label == "Payment method"
            ).value == ["2"]
            next(button for button in app.button if button.label == "01 · Overview").click()
            app.run(timeout=20)
            assert not app.exception
            assert app.title[0].value == "Executive Overview"
            assert next(
                widget for widget in app.multiselect if widget.label == "Payment method"
            ).value == ["2"]
    before = (artifacts / "latest.json").read_bytes()

    def failure(_):
        raise Blocked("Injected fixture failure")

    monkeypatch.setattr(pipeline, "stage", failure)
    with pytest.raises(Blocked, match="Injected"):
        pipeline.refresh("2020-02-29")
    assert (artifacts / "latest.json").read_bytes() == before
    assert (
        json.loads((artifacts / "last_failure.json").read_text(encoding="utf-8"))["status"]
        == "FAILED"
    )
    assert not (artifacts / "writer.lock").exists()
