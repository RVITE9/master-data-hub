"""Explain a golden record: where each value came from and why its records were merged.

    python explain.py CUS-000204
    python explain.py --search "la esperanza"
    python explain.py --record crm:001A001151
"""

from __future__ import annotations

import argparse
import json
import sys

import duckdb

from mdh import DATA


def domain_of(golden_id: str) -> str:
    return {"CUS": "customer", "PRD": "product"}[golden_id.split("-")[0]]


def show(con: duckdb.DuckDBPyConnection, golden_id: str) -> None:
    domain = domain_of(golden_id)
    golden = con.execute(f"SELECT * FROM mdm.golden_{domain} WHERE golden_id = ?", [golden_id]).fetchone()
    if not golden:
        sys.exit(f"{golden_id} not found")
    cols = [d[0] for d in con.description]
    g = dict(zip(cols, golden))
    print(f"{golden_id}  ({g['record_count']} records from {g['sources']}, match confidence {g['match_confidence']:.2f})\n")

    print("Golden record")
    for attr, value, source, source_id, rule in con.execute(
            f"SELECT attribute, value, source, source_id, rule FROM mdm.{domain}_lineage WHERE golden_id = ?",
            [golden_id]).fetchall():
        origin = f"{source}:{source_id}" if source else ""
        print(f"  {attr:<13} {value or '-':<45} {origin:<18} {rule}")

    name = "coalesce(trade_name, legal_name)" if domain == "customer" else "product_name"
    print("\nSource records")
    for key, label, updated in con.execute(f"""
            SELECT s.record_key, {name}, s.updated_at FROM std.{domain} s
            JOIN mdm.{domain}_xref x USING (record_key) WHERE x.golden_id = ? ORDER BY 1""", [golden_id]).fetchall():
        print(f"  {key:<18} {label:<45} updated {updated or 'unknown'}")

    print("\nWhy they were merged")
    rows = con.execute(f"""
        SELECT p.left_key, p.right_key, p.decision, p.rule, p.score, p.features
        FROM match.{domain}_pairs p
        JOIN mdm.{domain}_xref l ON l.record_key = p.left_key
        JOIN mdm.{domain}_xref r ON r.record_key = p.right_key
        WHERE l.golden_id = ? AND r.golden_id = ? AND p.decision = 'match'
        ORDER BY p.rule, p.score DESC""", [golden_id, golden_id]).fetchall()
    if not rows:
        print("  single record, nothing to merge")
    for left, right, _, rule, score, features in rows:
        evidence = ", ".join(f"{k} {v:.2f}" for k, v in json.loads(features).items() if v is not None)
        score_txt = f"score {score:.2f}" if score is not None else ""
        print(f"  {left} = {right}  [{rule}] {score_txt}  {evidence}")

    pending = con.execute(f"""SELECT left_key, right_key, score FROM stewardship.{domain}_queue
        WHERE ? IN (left_golden_id, right_golden_id)""", [golden_id]).fetchall()
    for left, right, score in pending:
        print(f"\nWaiting for a steward: {left} and {right} (score {score:.2f})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("golden_id", nargs="?")
    parser.add_argument("--search", help="find golden customers or products by name")
    parser.add_argument("--record", help="find the golden record of a source record, e.g. erp:1000005")
    args = parser.parse_args()
    con = duckdb.connect(str(DATA / "mdh.duckdb"), read_only=True)

    if args.search:
        like = f"%{args.search.lower()}%"
        for row in con.execute("""
                SELECT golden_id, coalesce(trade_name, legal_name), city, sources FROM mdm.golden_customer
                WHERE lower(strip_accents(coalesce(trade_name, '') || ' ' || coalesce(legal_name, ''))) LIKE strip_accents(?)
                UNION ALL
                SELECT golden_id, product_name, net_content, sources FROM mdm.golden_product
                WHERE lower(strip_accents(product_name)) LIKE strip_accents(?)
                ORDER BY 1 LIMIT 25""", [like, like]).fetchall():
            print("  ".join(str(x or "") for x in row))
        return
    if args.record:
        domain_rows = con.execute("""SELECT golden_id FROM mdm.customer_xref WHERE record_key = ?
            UNION ALL SELECT golden_id FROM mdm.product_xref WHERE record_key = ?""", [args.record] * 2).fetchall()
        if not domain_rows:
            sys.exit(f"{args.record} not found")
        show(con, domain_rows[0][0])
        return
    if not args.golden_id:
        parser.error("give a golden ID, --search or --record")
    show(con, args.golden_id)


if __name__ == "__main__":
    main()
