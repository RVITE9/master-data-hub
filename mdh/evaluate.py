"""Measure matching against the known true entities.

Only possible because the data is synthetic: generate.py writes the true
entity behind every source record. In a real project the same numbers come
from a sample labeled by the stewards. Pairwise precision answers "when we
merged two records, how often were they really the same?" and recall
answers "of the real duplicates, how many did we merge?".
"""

from __future__ import annotations

import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import duckdb


def _pairs(groups: dict[str, list[str]]) -> set[tuple[str, str]]:
    return {tuple(sorted(p)) for members in groups.values() for p in combinations(members, 2)}


def evaluate(con: duckdb.DuckDBPyConnection, truth_file: Path) -> list[dict]:
    truth = {}
    with truth_file.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            truth[(r["domain"], f"{r['source']}:{r['source_id']}")] = r["entity_id"]

    results = []
    for domain in ("customer", "product"):
        xref = con.execute(f"SELECT record_key, golden_id FROM mdm.{domain}_xref").fetchall()
        predicted, actual = defaultdict(list), defaultdict(list)
        for key, gid in xref:
            predicted[gid].append(key)
            actual[truth[(domain, key)]].append(key)
        p, a = _pairs(predicted), _pairs(actual)
        tp = len(p & a)
        queue = {tuple(sorted(r)) for r in con.execute(
            f"SELECT left_key, right_key FROM stewardship.{domain}_queue").fetchall()}
        precision = tp / len(p) if p else 1.0
        recall = tp / len(a) if a else 1.0
        results.append({
            "domain": domain,
            "records": len(xref),
            "true_entities": len(actual),
            "golden_records": len(predicted),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0,
            "review_pairs": len(queue),
            "review_pairs_true": len(queue & a),
        })
    con.execute("CREATE SCHEMA IF NOT EXISTS audit")
    con.execute("""CREATE OR REPLACE TABLE audit.match_quality (domain VARCHAR, records INTEGER,
        true_entities INTEGER, golden_records INTEGER, precision DOUBLE, recall DOUBLE, f1 DOUBLE,
        review_pairs INTEGER, review_pairs_true INTEGER)""")
    con.executemany("INSERT INTO audit.match_quality VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [list(r.values()) for r in results])
    return results
