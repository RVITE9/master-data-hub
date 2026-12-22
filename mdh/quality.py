"""Run the rules in config/quality_rules.yml and keep the history in audit.dq_results."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache

import duckdb
import yaml

from mdh import CONFIG


@lru_cache
def quality_rules() -> list[dict]:
    return yaml.safe_load((CONFIG / "quality_rules.yml").read_text(encoding="utf-8"))["rules"]


def _share(con: duckdb.DuckDBPyConnection, sql: str) -> tuple[float, int, int]:
    good, total = con.execute(sql).fetchone()
    good, total = int(good or 0), int(total or 0)
    return (good / total if total else 1.0), good, total


def evaluate_rule(con: duckdb.DuckDBPyConnection, rule: dict) -> tuple[bool, float, str]:
    table, where = rule["table"], rule.get("where", "TRUE")
    kind = rule["type"]

    if kind == "completeness":
        col = rule["column"]
        share, good, total = _share(con, f"SELECT count({col}), count(*) FROM {table} WHERE {where}")
        return share >= rule["min"], share, f"{good:,} of {total:,} records have {col}"

    if kind == "validity":
        col = rule["column"]
        share, good, total = _share(
            con, f"SELECT count(*) FILTER ({col}_valid), count({col}) FROM {table} WHERE {where}")
        return share >= rule["min"], share, f"{good:,} of {total:,} {col} values are valid"

    if kind == "condition":
        share, good, total = _share(
            con, f"SELECT count(*) FILTER ({rule['condition']}), count(*) FROM {table} WHERE {where}")
        return share >= rule["min"], share, f"{good:,} of {total:,} records pass"

    if kind == "unique":
        col = rule["column"]
        dupes = con.execute(f"""SELECT count(*) FROM (SELECT {col} FROM {table}
            WHERE {col} IS NOT NULL AND {where} GROUP BY 1 HAVING count(*) > 1)""").fetchone()[0]
        return dupes == 0, float(dupes), f"{dupes} {col} values used by more than one record"

    if kind == "linked_once":
        domain = rule["domain"]
        bad = con.execute(f"""SELECT count(*) FROM {table} s
            LEFT JOIN (SELECT record_key, count(*) n FROM mdm.{domain}_xref GROUP BY 1) x USING (record_key)
            WHERE coalesce(x.n, 0) <> 1""").fetchone()[0]
        return bad == 0, float(bad), f"{bad} source records not linked to exactly one golden record"

    raise ValueError(f"unknown rule type {kind}")


def run_checks(con: duckdb.DuckDBPyConnection) -> list[dict]:
    con.execute("CREATE SCHEMA IF NOT EXISTS audit")
    con.execute("""CREATE TABLE IF NOT EXISTS audit.dq_results (
        run_at TIMESTAMP, rule VARCHAR, domain VARCHAR, type VARCHAR, severity VARCHAR, owner VARCHAR,
        passed BOOLEAN, measured DOUBLE, threshold DOUBLE, detail VARCHAR)""")
    run_at = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    results = []
    for rule in quality_rules():
        passed, measured, detail = evaluate_rule(con, rule)
        results.append({
            "rule": rule["name"], "domain": rule["domain"], "type": rule["type"],
            "severity": rule["severity"], "owner": rule["owner"], "passed": passed,
            "measured": round(measured, 4), "threshold": rule.get("min"), "detail": detail,
        })
    con.executemany("INSERT INTO audit.dq_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [[run_at, *r.values()] for r in results])
    return results


def certified(results: list[dict]) -> bool:
    return all(r["passed"] for r in results if r["severity"] == "error")
