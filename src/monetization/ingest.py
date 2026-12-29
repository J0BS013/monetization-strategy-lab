"""Bounded typed ingestion, disjoint rejection audit, immutable content-addressed bronze."""

import csv
import json
from decimal import Decimal
from pathlib import Path

import duckdb
import polars as pl

from monetization.acquire import selections
from monetization.contracts import money, parse, required
from monetization.runtime import Blocked, config, digest, roots, sha256, utc, write_json


def schema(kind, header):
    fields = {k: pl.String for k in header}
    ints = (
        ["payment_method_id", "payment_plan_days", "is_auto_renew", "is_cancel"]
        if kind == "transactions"
        else ["city", "bd", "registered_via"]
        if kind == "members"
        else ["is_churn"]
    )
    fields.update({k: pl.Int64 for k in ints})
    if kind == "transactions":
        fields.update({k: pl.Date for k in ["transaction_date", "membership_expire_date"]})
        fields.update({k: pl.Decimal(18, 2) for k in ["actual_amount_paid", "plan_list_price"]})
        fields["quality_flags"] = pl.String
    if kind == "members":
        fields["registration_init_time"] = pl.Date
    fields.update(
        {
            "bronze_key": pl.String,
            "tuple_hash": pl.String,
            "source_hash": pl.String,
            "source_version": pl.String,
            "row_ordinal": pl.Int64,
        }
    )
    return fields


def convert(path, kind, destination, version, batch_size=25000):
    """One physical CSV record per ordinal; values never appear in public logs."""
    path, destination = Path(path), Path(destination)
    source_hash = sha256(path)
    if destination.exists():
        raise Blocked("Immutable ingestion destination already exists.")
    destination.mkdir(parents=True)
    rows, rejected, unreadable, accepted, batches = 0, 0, 0, [], 0
    raw_amount = Decimal(0)
    reject_amount = Decimal(0)
    accepted_amount = Decimal(0)
    minimum = maximum = None
    with (
        path.open(newline="", encoding="utf-8-sig") as f,
        (destination / "rejects.jsonl").open("w", encoding="utf-8") as rejects,
    ):
        reader = csv.DictReader(f, strict=True)
        header = reader.fieldnames or []
        reserved = {
            "bronze_key",
            "tuple_hash",
            "source_hash",
            "source_version",
            "row_ordinal",
            "quality_flags",
            "partition",
        }
        if set(header) & reserved:
            raise Blocked("Schema contains reserved provenance fields.")
        if len(header) != len(set(header)) or not set(required(kind)).issubset(header):
            raise Blocked("Missing/duplicate required columns; schema drift.")
        typed_schema = schema(kind, header)

        def flush():
            nonlocal batches
            if not accepted:
                return
            frame = pl.DataFrame(accepted, schema=typed_schema)
            if kind == "transactions":
                frame = frame.with_columns(
                    pl.col("transaction_date").dt.strftime("%Y-%m").alias("partition")
                )
                for partition, subset in frame.partition_by("partition", as_dict=True).items():
                    folder = (
                        destination / ("year=" + partition[0][:4]) / ("month=" + partition[0][5:])
                    )
                    folder.mkdir(parents=True, exist_ok=True)
                    subset.drop("partition").write_parquet(
                        folder / f"part-{batches:06}.parquet", compression="zstd"
                    )
            else:
                frame.write_parquet(destination / f"part-{batches:06}.parquet", compression="zstd")
            batches += 1
            accepted.clear()
            write_json(
                destination / "progress.json",
                {
                    "status": "CONVERTING",
                    "physical_rows_processed": rows,
                    "accepted_rows_processed": accepted_count,
                    "batches_written": batches,
                    "updated_utc": utc(),
                },
            )

        accepted_count = 0
        for ordinal, row in enumerate(reader, 1):
            rows += 1
            readable = None
            if kind == "transactions":
                try:
                    readable = money(row.get("actual_amount_paid"))
                    raw_amount += readable
                except ValueError:
                    unreadable += 1
            try:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError("ragged_row")
                parsed = parse(row, kind)
            except ValueError as exc:
                rejected += 1
                if readable is not None:
                    reject_amount += readable
                rejects.write(
                    json.dumps(
                        {
                            "ordinal": ordinal,
                            "source_hash": source_hash,
                            "reason": str(exc),
                            "row_hash": digest(row),
                            "readable_paid": str(readable) if readable is not None else None,
                            "row": row,
                        }
                    )
                    + "\n"
                )
                continue
            if kind == "transactions":
                accepted_amount += parsed["actual_amount_paid"]
                d = parsed["transaction_date"]
                minimum = min(minimum, d) if minimum else d
                maximum = max(maximum, d) if maximum else d
            normalized = {k: parsed[k] for k in required(kind)}
            parsed.update(
                bronze_key=f"{source_hash}:{ordinal}",
                tuple_hash=digest(normalized),
                source_hash=source_hash,
                source_version=version,
                row_ordinal=ordinal,
            )
            accepted.append(parsed)
            accepted_count += 1
            if len(accepted) >= batch_size:
                flush()
        flush()
    if not accepted_count:
        raise Blocked("No accepted rows; input cannot be built.")
    result = {
        "source_hash": source_hash,
        "source_version": version,
        "logical_source": kind,
        "physical_rows": rows,
        "accepted": accepted_count,
        "rejects": rejected,
        "unreadable_paid": unreadable,
        "parsed_raw_paid": str(raw_amount),
        "accepted_paid": str(accepted_amount),
        "rejected_readable_paid": str(reject_amount),
        "min_date": minimum,
        "max_date": maximum,
        "schema_signature": digest({k: str(v) for k, v in typed_schema.items()}),
        "source_columns": header,
        "unexpected_columns": sorted(set(header) - set(required(kind))),
        "created_utc": utc(),
    }
    assert rows == accepted_count + rejected
    assert raw_amount == accepted_amount + reject_amount
    write_json(
        destination / "progress.json",
        {
            "status": "AUDITING",
            "physical_rows_processed": rows,
            "accepted_rows_processed": accepted_count,
            "updated_utc": utc(),
        },
    )
    with duckdb.connect() as audit:
        settings = config()
        audit.execute("set memory_limit=?", [settings["memory_limit"]])
        audit.execute("set threads=?", [settings["threads"]])
        audit.execute("set temp_directory=?", [str(destination / "audit-temp")])
        duplicates = audit.execute(
            "select coalesce(sum(n-1),0) from (select tuple_hash,count(*) n from read_parquet(?,hive_partitioning=false) group by 1 having count(*)>1)",
            [str(destination / "**/*.parquet")],
        ).fetchone()[0]
        if kind == "transactions":
            count, total = audit.execute(
                "select count(*),sum(actual_amount_paid) from read_parquet(?,hive_partitioning=false)",
                [str(destination / "**/*.parquet")],
            ).fetchone()
            if count != accepted_count or total != accepted_amount:
                raise Blocked("Parser-to-Parquet row/amount reconciliation failed.")
            result["quality_profile"] = dict(
                zip(
                    [
                        "negative_paid",
                        "invalid_duration",
                        "above_list",
                        "cancel",
                        "unknown_auto",
                        "unknown_cancel",
                    ],
                    audit.execute(
                        """select
              count(*) filter(where actual_amount_paid<0),count(*) filter(where payment_plan_days<=0 or payment_plan_days is null),
              count(*) filter(where actual_amount_paid>plan_list_price),count(*) filter(where is_cancel=1),
              count(*) filter(where is_auto_renew is null),count(*) filter(where is_cancel is null)
              from read_parquet(?,hive_partitioning=false)""",
                        [str(destination / "**/*.parquet")],
                    ).fetchone(),
                    strict=True,
                )
            )
        else:
            count = audit.execute(
                "select count(*) from read_parquet(?,hive_partitioning=false)",
                [str(destination / "**/*.parquet")],
            ).fetchone()[0]
            if count != accepted_count:
                raise Blocked("Parser-to-Parquet count reconciliation failed.")
    result["within_file_repeat_rows"] = duplicates
    result["duplicate_policy"] = "all within-file physical repeats retained"
    result["parquet_parts"] = {
        str(p.relative_to(destination)).replace("\\", "/"): sha256(p)
        for p in sorted(destination.rglob("*.parquet"))
    }
    write_json(destination / "profile.json", result)
    write_json(destination / "progress.json", {"status": "PASS", "updated_utc": utc()})
    return result


def ingest():
    data, _ = roots()
    items = selections()
    profiles = []
    for item in items:
        kind = item["logical_source"]
        if kind not in ("transactions", "members", "labels"):
            raise Blocked("Unknown logical source.")
        destination = data / "parquet" / item["sha256"]
        if destination.exists():
            p = destination / "profile.json"
            if not p.exists():
                raise Blocked("Incomplete prior ingest; quarantine it before retry.")
            profile = json.loads(p.read_text(encoding="utf-8"))
            verify_parts(destination, profile)
            if profile["source_version"] != item["version"]:
                raise Blocked(
                    "Immutable source version differs from selection; resolve provenance before reuse."
                )
        else:
            profile = convert(data / "raw" / item["filename"], kind, destination, item["version"])
        profile.update(
            {
                k: item.get(k)
                for k in [
                    "filename",
                    "source_url",
                    "retrieved_at_utc",
                    "version",
                    "archive_sha256",
                    "archive_filename",
                ]
            }
        )
        profile["bytes"] = (data / "raw" / item["filename"]).stat().st_size
        profiles.append(profile)
    manifest = {"competition": "kkbox-churn-prediction-challenge", "inputs": profiles}
    write_json(data / "manifests/ingest.json", manifest)
    if any(p["unreadable_paid"] for p in profiles):
        raise Blocked(
            "Unreadable monetary values: financial sign-off blocked. See private quarantine."
        )
    return manifest


def verify_parts(destination, profile):
    if not profile.get("parquet_parts"):
        raise Blocked("Old ingestion lacks part integrity hashes; quarantine and reingest.")
    actual = {
        str(p.relative_to(destination)).replace("\\", "/") for p in destination.rglob("*.parquet")
    }
    if actual != set(profile["parquet_parts"]):
        raise Blocked("Parquet part set changed; no build allowed.")
    for relative, expected in profile["parquet_parts"].items():
        part = (destination / relative).resolve()
        if (
            not part.is_relative_to(destination.resolve())
            or not part.is_file()
            or sha256(part) != expected
        ):
            raise Blocked("Parquet integrity failed; no build allowed.")
