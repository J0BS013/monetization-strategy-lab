import json

import pytest

from monetization.runtime import Blocked, config, current, open_database


def test_private_config_overlay_and_unknown_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_DATA_ROOT", str(tmp_path))
    (tmp_path / "analysis_config.json").write_text(
        json.dumps({"threads": 1, "currency": "NTD"}), encoding="utf-8"
    )
    assert config()["threads"] == 1
    assert config()["currency"] == "NTD"
    (tmp_path / "analysis_config.json").write_text(
        json.dumps({"unexpected_setting": True}), encoding="utf-8"
    )
    with pytest.raises(Blocked, match="unsupported keys"):
        config()


def test_capped_read_only_database(tmp_path):
    path = tmp_path / "test.duckdb"
    settings = {"threads": 1, "memory_limit": "1GB"}
    with open_database(path, settings=settings) as db:
        db.execute("create table fixture(value integer)")
        assert db.execute("select current_setting('threads')").fetchone()[0] == 1
    with open_database(path, read_only=True, settings=settings) as db:
        with pytest.raises(Exception, match="read-only"):
            db.execute("insert into fixture values (1)")


def test_invalid_success_pointer_stays_unavailable(tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_ARTIFACT_ROOT", str(tmp_path))
    (tmp_path / "latest.json").write_text(
        json.dumps({"status": "PASS", "run_id": "../../outside"}), encoding="utf-8"
    )
    with pytest.raises(Blocked, match="Data not loaded"):
        current()
