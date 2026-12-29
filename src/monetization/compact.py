"""Compact accepted Parquet without altering a physical record or its provenance."""

import json
import math
import os
import shutil
import uuid
from collections import defaultdict
from pathlib import Path

from monetization.acquire import access, private_storage, selections
from monetization.ingest import verify_parts
from monetization.runtime import Blocked, digest, open_database, roots, sha256, utc, write_json


def compact_tree(original, staged, settings):
    original, staged = Path(original).resolve(), Path(staged).resolve()
    profile = json.loads((original / "profile.json").read_text(encoding="utf-8"))
    verify_parts(original, profile)
    if staged.exists():
        raise Blocked("Compaction destination already exists.")
    staged.mkdir(parents=True)
    groups = defaultdict(list)
    for relative in sorted(profile["parquet_parts"]):
        groups[str(Path(relative).parent)].append(str(original / relative))
    with open_database(staged / "proof.duckdb", settings=settings) as db:
        for relative, files in groups.items():
            write_json(
                staged / "progress.json",
                {"status": "COMPACTING", "partition": relative, "updated_utc": utc()},
            )
            target = staged / relative / "part-000000.parquet"
            target.parent.mkdir(parents=True, exist_ok=True)
            target_sql = "'" + target.as_posix().replace("'", "''") + "'"
            db.execute(
                f"copy (select * from read_parquet(?,union_by_name=true,hive_partitioning=false)) to {target_sql} (format parquet,compression zstd,row_group_size 122880)",
                [files],
            )
            n = db.execute(
                "select count(*) from read_parquet(?,hive_partitioning=false)", [files]
            ).fetchone()[0]
            buckets = max(1, math.ceil(n / 500000))
            # Disjoint ordinal buckets bound the memory of exact full-row EXCEPT ALL.
            for bucket in range(buckets):
                different = db.execute(
                    """with old_rows as materialized (
                    select * from read_parquet(?,hive_partitioning=false) where row_ordinal % ? = ?),
                    new_rows as materialized (select * from read_parquet(?,hive_partitioning=false) where row_ordinal % ? = ?)
                    select count(*) from ((select * from old_rows except all select * from new_rows)
                    union all (select * from new_rows except all select * from old_rows))""",
                    [files, buckets, bucket, str(target), buckets, bucket],
                ).fetchone()[0]
                if different:
                    raise Blocked("Exact full-row compaction proof failed; original preserved.")
    if (original / "rejects.jsonl").exists():
        shutil.copyfile(original / "rejects.jsonl", staged / "rejects.jsonl")
    profile["compaction"] = {
        "status": "PASS",
        "method": "bidirectional full-row EXCEPT ALL in disjoint ordinal buckets",
        "source_layout_hash": digest(profile["parquet_parts"]),
        "completed_utc": utc(),
    }
    profile["layout_version"] = "compacted-v1"
    profile["parquet_parts"] = {
        str(p.relative_to(staged)).replace("\\", "/"): sha256(p)
        for p in sorted(staged.rglob("*.parquet"))
    }
    write_json(staged / "profile.json", profile)
    write_json(staged / "progress.json", {"status": "PASS", "updated_utc": utc()})
    return profile


def compact_pending_sources(settings):
    access()
    private_storage()
    data, artifacts = roots()
    if (artifacts / "latest.json").exists():
        raise Blocked("Pre-publication compaction only; a successful run already exists.")
    audit = []
    for item in selections():
        original = (data / "parquet" / item["sha256"]).resolve()
        profile = json.loads((original / "profile.json").read_text(encoding="utf-8"))
        if profile.get("layout_version") == "compacted-v1":
            continue
        attempt = uuid.uuid4().hex
        staged = (data / "staging" / attempt).resolve()
        backup = (data / "layout_archive" / (item["sha256"] + "-" + attempt)).resolve()
        if not all(p.is_relative_to(data.resolve()) for p in [original, staged, backup]):
            raise Blocked("Compaction path escaped private data root.")
        compacted = compact_tree(original, staged, settings)
        backup.parent.mkdir(parents=True, exist_ok=True)
        write_json(
            data / "manifests" / ("compaction-" + attempt + ".json"),
            {
                "status": "VERIFIED",
                "source_hash": item["sha256"],
                "original": str(original),
                "backup": str(backup),
                "staged": str(staged),
                "proof": compacted["compaction"],
            },
        )
        os.replace(original, backup)
        try:
            os.replace(staged, original)
        except Exception:
            os.replace(backup, original)
            raise
        audit.append({"filename": item["filename"], "status": "PASS"})
    write_json(
        data / "manifests/compaction.json",
        {"status": "PASS", "sources": audit, "completed_utc": utc()},
    )
    return {"status": "PASS", "operation": "lossless pre-publication Parquet compaction"}
