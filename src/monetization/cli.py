"""Stable CLI. 0=success, 2=blocked prerequisite, 1=unexpected private failure."""

import argparse
import json
from datetime import date

from monetization import acquire, pipeline
from monetization.churn_audit import audit
from monetization.compact import compact_pending_sources
from monetization.ingest import ingest
from monetization.memo import memo_template
from monetization.reconcile import reconcile
from monetization.runtime import Blocked, config, open_database, roots


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("preflight")
    a = commands.add_parser("acquire")
    group = a.add_mutually_exclusive_group(required=True)
    group.add_argument("--manifest-only", action="store_true")
    group.add_argument("--confirm-access", action="store_true")
    a.add_argument("--file", action="append", default=[])
    a = commands.add_parser("extract")
    a.add_argument("archive")
    a.add_argument("destination")
    for name in ["build", "refresh"]:
        a = commands.add_parser(name)
        a.add_argument("--as-of", type=date.fromisoformat, required=True)
    for name in [
        "ingest",
        "compact",
        "reconcile",
        "forecast",
        "retention",
        "memo",
        "audit-churn-labels",
    ]:
        commands.add_parser(name)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == "preflight":
            result = acquire.preflight()
            print(json.dumps(result, indent=2))
            return (
                0
                if result["G0"] == "PASS"
                and (result["credentials_present"] or result.get("local_input_gate") == "PASS")
                and result["disk_gate"] == "PASS"
                and result["private_storage_gate"] == "PASS"
                else 2
            )
        if args.command == "acquire":
            result = acquire.acquire(args.manifest_only, args.file)
        elif args.command == "extract":
            acquire.access()
            acquire.private_storage()
            data, _ = roots()
            from pathlib import Path

            if not Path(args.archive).resolve().is_relative_to(
                (data / "raw").resolve()
            ) or not Path(args.destination).resolve().is_relative_to((data / "raw").resolve()):
                raise Blocked(
                    "Keep original archive and extraction destination under private data/raw."
                )
            result = acquire.extract_archive(args.archive, args.destination)
        elif args.command == "refresh":
            result = pipeline.refresh(args.as_of)
        elif args.command == "audit-churn-labels":
            result = audit()
        elif args.command == "ingest":
            with pipeline.writer():
                manifest = ingest()
            result = {"status": "PASS", "sources": len(manifest["inputs"])}
        elif args.command == "compact":
            with pipeline.writer():
                result = compact_pending_sources(config())
        elif args.command == "memo" and not (roots()[1] / "candidate.json").exists():
            destination = roots()[1] / "executive_memo_NOT_RUN.md"
            destination.parent.mkdir(parents=True, exist_ok=True)
            memo_template(destination)
            result = {"status": "NOT RUN", "reason": "No real-data candidate; template only"}
        else:
            with pipeline.writer():
                if args.command == "build":
                    _, metadata = pipeline.stage(args.as_of)
                    result = {"status": "STAGED", "run_id": metadata["run_id"]}
                else:
                    run_dir, metadata = pipeline.candidate()
                    if args.command == "reconcile":
                        with open_database(run_dir / "warehouse.duckdb", read_only=True) as db:
                            result = reconcile(db)
                    elif args.command in ("forecast", "retention"):
                        pipeline.models(run_dir, metadata, args.command)
                        result = {"status": "PASS", "task": args.command}
                    else:
                        pipeline.memo(run_dir, metadata)
                        result = {"status": metadata["memo_status"]}
        print(json.dumps(result, indent=2))
        return 0
    except Blocked as exc:
        print(f"BLOCKED: {exc}")
        return 2
    except Exception as exc:
        # No source records, provider output, credential strings or paths in stdout.
        print(f"FAILED: {type(exc).__name__}. Inspect private run logs; no new run promoted.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
