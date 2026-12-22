"""The steward's work queue: pairs the rules were not sure about."""

from __future__ import annotations

import duckdb


def build_queue(con: duckdb.DuckDBPyConnection, domain: str) -> None:
    """Review pairs whose records are not already in the same golden record, strongest first."""
    con.execute("CREATE SCHEMA IF NOT EXISTS stewardship")
    con.execute(f"""
        CREATE OR REPLACE TABLE stewardship.{domain}_queue AS
        SELECT '{domain}' AS domain, p.left_key, p.right_key, gl.golden_id AS left_golden_id,
               gr.golden_id AS right_golden_id, p.score, p.features
        FROM match.{domain}_pairs p
        JOIN mdm.{domain}_xref gl ON gl.record_key = p.left_key
        JOIN mdm.{domain}_xref gr ON gr.record_key = p.right_key
        WHERE p.decision = 'review' AND gl.golden_id <> gr.golden_id
        ORDER BY p.score DESC, p.left_key, p.right_key""")
