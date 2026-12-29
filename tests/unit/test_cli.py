import json

from monetization.cli import main


def test_access_missing_and_no_download(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MSL_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("MSL_ARTIFACT_ROOT", str(tmp_path / "artifacts"))
    assert main(["acquire", "--manifest-only"]) == 2
    assert "G0" in capsys.readouterr().out
    assert not (tmp_path / "raw").exists()


def test_preflight_accepts_verified_manual_files_without_api_token(monkeypatch):
    from monetization import acquire

    monkeypatch.setattr(
        acquire,
        "preflight",
        lambda: {
            "G0": "PASS",
            "credentials_present": False,
            "local_input_gate": "PASS",
            "disk_gate": "PASS",
            "private_storage_gate": "PASS",
        },
    )
    assert main(["preflight"]) == 0


def test_not_run_memo(tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_ARTIFACT_ROOT", str(tmp_path))
    assert main(["memo"]) == 0
    assert "NOT RUN" in (tmp_path / "executive_memo_NOT_RUN.md").read_text(encoding="utf-8")


def test_no_rules_acceptance_by_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_DATA_ROOT", str(tmp_path))
    assert main(["acquire", "--confirm-access"]) == 2
    assert not (tmp_path / "access_record.json").exists()


def test_g0_no_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("KAGGLE_CONFIG_DIR", str(tmp_path / "no-credentials"))
    for name in ["KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN"]:
        monkeypatch.delenv(name, raising=False)
    (tmp_path / "access_record.json").write_text(
        json.dumps(
            {
                "owner_confirmed": True,
                "eligibility_confirmed": True,
                "private_educational_use": True,
                "confirmed_at_utc": "TEST",
                "competition": "kkbox-churn-prediction-challenge",
            }
        )
    )
    assert main(["acquire", "--manifest-only"]) == 2
