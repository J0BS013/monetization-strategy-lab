from decimal import Decimal
from pathlib import Path

import polars as pl
import pytest

from monetization.acquire import safe_member
from monetization.contracts import date, money
from monetization.ingest import convert, verify_parts
from monetization.runtime import Blocked

FIXTURE = Path(__file__).parents[1] / "fixtures/transactions.csv"


def test_physical_rows_decimal_and_duplicates(tmp_path):
    p = convert(FIXTURE, "transactions", tmp_path / "bronze", "test-only", batch_size=2)
    assert p["physical_rows"] == p["accepted"] == 5
    assert p["accepted_paid"] == "330.00"
    assert p["within_file_repeat_rows"] == 1
    verify_parts(tmp_path / "bronze", p)
    frame = pl.scan_parquet(str(tmp_path / "bronze/**/*.parquet")).collect()
    assert frame["bronze_key"].n_unique() == 5
    assert frame["tuple_hash"].n_unique() == 4
    assert frame["actual_amount_paid"].sum() == Decimal("330")


@pytest.mark.parametrize("value", ["NaN", "bad", "1.001", "Infinity", None])
def test_money_reject(value):
    with pytest.raises(ValueError):
        money(value)


def test_date_boundary():
    assert str(date("20200229")) == "2020-02-29"
    with pytest.raises(ValueError):
        date("20210229")


def test_schema_drift(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("msno,paid\nTEST,1\n")
    with pytest.raises(Blocked, match="schema"):
        convert(p, "transactions", tmp_path / "out", "test")


@pytest.mark.parametrize(
    "name", ["../transactions.csv", "C:/transactions.csv", "evil.csv", "/transactions.csv"]
)
def test_traversal(name, tmp_path):
    with pytest.raises(Blocked):
        safe_member(name, tmp_path)


def test_reject_partition(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text(FIXTURE.read_text(encoding="utf-8") + "BAD,1,30,100,oops,1,20200104,20200204,0\n")
    result = convert(p, "transactions", tmp_path / "out", "test")
    assert result["rejects"] == result["unreadable_paid"] == 1
    assert result["physical_rows"] == 6


def test_parquet_tampering_fails(tmp_path):
    p = convert(FIXTURE, "transactions", tmp_path / "bronze", "TEST ONLY")
    part = next((tmp_path / "bronze").rglob("*.parquet"))
    part.write_bytes(b"changed")
    with pytest.raises(Blocked, match="integrity"):
        verify_parts(tmp_path / "bronze", p)
