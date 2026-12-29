from pathlib import Path

import duckdb

from monetization.compact import compact_tree
from monetization.ingest import convert, verify_parts


def test_compaction_preserves_all_physical_rows_and_duplicates(tmp_path):
    fixture = Path(__file__).parents[1] / "fixtures/transactions.csv"
    original = tmp_path / "original"
    before = convert(fixture, "transactions", original, "TEST ONLY", batch_size=1)
    after = compact_tree(original, tmp_path / "staged", {"threads": 1, "memory_limit": "1GB"})
    assert after["accepted"] == before["accepted"] == 5
    assert after["accepted_paid"] == before["accepted_paid"]
    assert after["compaction"]["status"] == "PASS"
    assert len(after["parquet_parts"]) < len(before["parquet_parts"])
    verify_parts(original, before)
    verify_parts(tmp_path / "staged", after)
    with duckdb.connect() as db:
        assert db.execute(
            "select count(*),count(distinct tuple_hash) from read_parquet(?,hive_partitioning=false)",
            [str(tmp_path / "staged/**/*.parquet")],
        ).fetchone() == (5, 4)
