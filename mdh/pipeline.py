"""Run the hub end to end.

    raw          source extracts as received
    std          one standardized shape per domain, with validity flags
    match        candidate pairs, scores, decisions and the evidence behind them
    registry     golden IDs, kept between runs so they stay stable
    mdm          golden records, cross-reference and attribute lineage
    stewardship  the review queue
    audit        quality results and match quality, kept as history
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from mdh import DATA, evaluate, matching, quality, report, stage, stewardship, survivorship
from mdh.generate import generate

REBUILT = ["raw", "std", "match", "mdm", "stewardship"]


def run(data_dir: Path = DATA, db_path: Path | None = None, *, write_reports: Path | None = None,
        quiet: bool = False) -> dict:
    sources = data_dir / "sources"
    if not sources.exists():
        generate(data_dir)
    db_path = db_path or data_dir / "mdh.duckdb"
    con = duckdb.connect(str(db_path))
    try:
        for schema in REBUILT:
            con.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        stage.load_raw(con, sources)
        stage.build_std(con)
        for domain in ("customer", "product"):
            clusters = matching.run(con, domain)
            ids = survivorship.assign_ids(con, domain, clusters)
            survivorship.build(con, domain, ids)
            stewardship.build_queue(con, domain)
        checks = quality.run_checks(con)
        match_quality = evaluate.evaluate(con, data_dir / "truth" / "entities.csv")
        summary = {"checks": checks, "match_quality": match_quality, "certified": quality.certified(checks)}
        if write_reports:
            report.write(con, write_reports, checks, match_quality)
        if not quiet:
            print(report.console_summary(con, checks, match_quality))
        return summary
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the golden records and the quality scorecard.")
    parser.add_argument("--reports", type=Path, default=Path("reports"), help="where to write the scorecard")
    args = parser.parse_args()
    run(write_reports=args.reports)


if __name__ == "__main__":
    main()
