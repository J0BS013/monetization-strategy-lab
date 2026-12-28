from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / "app/Home.py", *sorted((ROOT / "app/pages").glob("*.py"))]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_no_data(page, tmp_path, monkeypatch):
    monkeypatch.setenv("MSL_ARTIFACT_ROOT", str(tmp_path / "no-artifacts"))
    app = AppTest.from_file(str(page)).run(timeout=20)
    assert not app.exception
    assert any("Data not loaded" in item.value for item in app.info)
    assert len(app.metric) == 0
    assert len(app.dataframe) == 0
