"""The pipeline end to end, on a fresh copy of the synthetic data."""

import csv

from mdh.pipeline import run


def test_run_is_certified(built):
    _, summary = built
    assert summary["certified"]


def test_match_quality(built):
    _, summary = built
    mq = {m["domain"]: m for m in summary["match_quality"]}
    assert mq["customer"]["precision"] >= 0.99
    assert mq["customer"]["recall"] >= 0.90
    assert mq["product"]["precision"] >= 0.99
    assert mq["product"]["recall"] >= 0.95


def test_every_source_record_has_one_golden_record(con):
    for domain in ("customer", "product"):
        orphans = con.execute(f"""SELECT count(*) FROM std.{domain} s
            LEFT JOIN mdm.{domain}_xref x USING (record_key) WHERE x.golden_id IS NULL""").fetchone()[0]
        assert orphans == 0
        dupes = con.execute(f"SELECT count(*) - count(DISTINCT record_key) FROM mdm.{domain}_xref").fetchone()[0]
        assert dupes == 0


def test_no_golden_record_mixes_two_rfcs(con):
    mixed = con.execute("""SELECT x.golden_id FROM mdm.customer_xref x JOIN std.customer s USING (record_key)
        WHERE s.tax_id_valid GROUP BY 1 HAVING count(DISTINCT s.tax_id) > 1""").fetchall()
    assert mixed == []


def test_address_comes_from_one_record(con):
    """Street and postal code always come from the same source record."""
    split = con.execute("""SELECT golden_id FROM mdm.customer_lineage
        WHERE attribute IN ('street', 'postal_code', 'city', 'state') AND source IS NOT NULL
        GROUP BY 1 HAVING count(DISTINCT source || source_id) > 1""").fetchall()
    assert split == []


def test_newest_address_wins(con):
    """When records disagree on the address, the golden record has the most recently updated one."""
    stale = con.execute("""
        WITH winner AS (
            SELECT l.golden_id, s.updated_at FROM mdm.customer_lineage l
            JOIN std.customer s ON s.source = l.source AND s.source_id = l.source_id
            WHERE l.attribute = 'street')
        SELECT count(*) FROM winner w JOIN mdm.customer_xref x USING (golden_id)
        JOIN std.customer s USING (record_key)
        WHERE s.source IN ('erp', 'crm') AND s.street IS NOT NULL AND s.updated_at > w.updated_at""").fetchone()[0]
    assert stale == 0


def test_inactive_material_never_wins(con):
    blocked = con.execute("""SELECT count(*) FROM mdm.golden_product g
        JOIN std.product s ON s.source = 'erp' AND s.source_id = g.erp_material
        WHERE s.status <> 'ACTIVE'""").fetchone()[0]
    assert blocked == 0


def test_steward_decisions_are_applied(con):
    same = con.execute("""SELECT count(DISTINCT golden_id) FROM mdm.customer_xref
        WHERE record_key IN ('crm:001A001151', 'crm:001A001153')""").fetchone()[0]
    apart = con.execute("""SELECT count(DISTINCT golden_id) FROM mdm.customer_xref
        WHERE record_key IN ('app:u000775', 'crm:001A000040')""").fetchone()[0]
    assert same == 1 and apart == 2
    queued = con.execute("""SELECT count(*) FROM stewardship.customer_queue
        WHERE left_key = 'app:u000775' AND right_key = 'crm:001A000040'""").fetchone()[0]
    assert queued == 0


def test_golden_ids_are_stable_across_runs(built):
    data, _ = built
    import duckdb

    def ids():
        c = duckdb.connect(str(data / "mdh.duckdb"), read_only=True)
        try:
            return c.execute("SELECT record_key, golden_id FROM mdm.customer_xref ORDER BY 1").fetchall()
        finally:
            c.close()

    before = ids()
    run(data, quiet=True)
    assert ids() == before


def test_review_queue_is_mostly_real_duplicates(built):
    _, summary = built
    cust = next(m for m in summary["match_quality"] if m["domain"] == "customer")
    assert cust["review_pairs"] > 0
    assert cust["review_pairs_true"] / cust["review_pairs"] >= 0.75


def test_review_queue_file_is_written(built):
    data, _ = built
    with (data / "reports" / "review_queue.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows and {"left_key", "right_key", "score"} <= set(rows[0])
