"""Single-writer dbt runner; all stdout and SQL outputs stay private."""

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

from monetization.runtime import ROOT, Blocked


def dbt_build(
    run_dir,
    transaction_paths,
    member_paths,
    as_of,
    coverage_start,
    coverage_end,
    settings,
    label_sources=None,
):
    run_dir = Path(run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    profile_dir = run_dir / "profile"
    profile_dir.mkdir(exist_ok=True)
    profile = {
        "monetization": {
            "target": "local",
            "outputs": {
                "local": {
                    "type": "duckdb",
                    "path": str(run_dir / "warehouse.duckdb"),
                    "threads": settings.get("dbt_threads", 1),
                    # Connection-global options must not be SET again for each
                    # dbt cursor after DuckDB has started spilling to disk.
                    "config_options": {
                        "threads": settings["threads"],
                        "memory_limit": settings["memory_limit"],
                        "temp_directory": str(run_dir / "temp"),
                        "preserve_insertion_order": False,
                    },
                }
            },
        }
    }
    (profile_dir / "profiles.yml").write_text(yaml.safe_dump(profile))
    variables = {
        "transactions_paths": [str(p).replace("\\", "/") for p in transaction_paths],
        "members_paths": [str(p).replace("\\", "/") for p in member_paths],
        "label_sources": label_sources or [],
        "as_of": str(as_of),
        "state_partitions": settings.get("state_partitions", 16),
        "coverage_start": str(coverage_start),
        "coverage_end": str(coverage_end),
    }
    executable = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    env = dict(os.environ, DBT_SEND_ANONYMOUS_USAGE_STATS="false", DO_NOT_TRACK="1")
    with (run_dir / "dbt.log").open("w", encoding="utf-8") as log:
        result = subprocess.run(
            [
                str(executable),
                "build",
                "--project-dir",
                str(ROOT / "warehouse"),
                "--profiles-dir",
                str(profile_dir),
                "--target-path",
                str(run_dir / "dbt-target"),
                "--log-path",
                str(run_dir / "dbt-logs"),
                "--vars",
                json.dumps(variables),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        )
    if result.returncode:
        raise Blocked("dbt quality gate failed; inspect private run log. Last good run preserved.")
    return run_dir / "warehouse.duckdb"
