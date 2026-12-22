"""Assign stable golden IDs and build the golden records with their lineage.

Golden IDs are kept in registry.golden_ids, which is never rebuilt. When a
cluster contains records that already had an ID, it keeps the ID most of
them had, so the same customer has the same ID run after run, even as new
records arrive. IDs that stop being used are recorded as merged or retired,
never reused.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache

import duckdb
import yaml

from mdh import CONFIG
from mdh.db import insert
from mdh.matching import records, usable

PREFIX = {"customer": "CUS", "product": "PRD"}
STD_FIELD = {  # survivorship attribute -> std column, when the names differ
    "product": {"erp_material": "source_id"},
}


@lru_cache
def survivorship_rules() -> dict:
    return yaml.safe_load((CONFIG / "survivorship.yml").read_text(encoding="utf-8"))


# ----------------------------------------------------------------- registry

def ensure_registry(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS registry")
    con.execute("""CREATE TABLE IF NOT EXISTS registry.golden_ids (
        domain VARCHAR, record_key VARCHAR, golden_id VARCHAR, PRIMARY KEY (domain, record_key))""")
    con.execute("""CREATE TABLE IF NOT EXISTS registry.id_events (
        domain VARCHAR, golden_id VARCHAR, event VARCHAR, detail VARCHAR, logged_at TIMESTAMP DEFAULT now())""")


def assign_ids(con: duckdb.DuckDBPyConnection, domain: str, clusters: dict[str, str]) -> dict[str, str]:
    """Map each record to a golden ID, reusing the IDs its cluster already had."""
    ensure_registry(con)
    previous = dict(con.execute(
        "SELECT record_key, golden_id FROM registry.golden_ids WHERE domain = ?", [domain]).fetchall())
    members = defaultdict(list)
    for rec, rep in clusters.items():
        members[rep].append(rec)

    prefix = PREFIX[domain]
    used = {int(g.split("-")[1]) for g in previous.values()}
    next_no = max(used, default=0) + 1
    taken: set[str] = set()
    result: dict[str, str] = {}
    events = []

    # Bigger clusters choose first, so when a golden record splits, the larger part keeps the ID.
    for rep in sorted(members, key=lambda r: (-len(members[r]), r)):
        recs = sorted(members[rep])
        votes = Counter(previous[r] for r in recs if r in previous and previous[r] not in taken)
        if votes:
            gid = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            for other in sorted(set(votes) - {gid}):
                events.append((domain, other, "merged", f"into {gid}"))
                taken.add(other)
        else:
            gid = f"{prefix}-{next_no:06d}"
            next_no += 1
            if any(r in previous for r in recs):
                events.append((domain, gid, "split", "records moved from an existing golden record"))
        taken.add(gid)
        for r in recs:
            result[r] = gid

    retired = set(previous.values()) - taken
    events += [(domain, g, "retired", "no records left") for g in sorted(retired)]

    con.execute("DELETE FROM registry.golden_ids WHERE domain = ?", [domain])
    insert(con, "registry.golden_ids", [(domain, r, g) for r, g in sorted(result.items())])
    if events:
        con.executemany("INSERT INTO registry.id_events (domain, golden_id, event, detail) VALUES (?, ?, ?, ?)", events)
    return result


# ------------------------------------------------------------ survivorship

def _value(domain: str, rec: dict, attr: str, valid_only: bool):
    field = STD_FIELD.get(domain, {}).get(attr, attr)
    if field == "source_id":
        return rec["source_id"]
    return usable(rec, field) if valid_only else rec.get(field)


SMALL_WORDS = {"y", "de", "del", "la", "el", "los", "las"}


def name_case(value):
    """'VINOS Y LICORES EL FARO' or 'vinos y licores el faro' -> 'Vinos y Licores El Faro'."""
    if not isinstance(value, str) or not (value.isupper() or value.islower()):
        return value
    words = value.lower().split()
    return " ".join(w if (i and w in SMALL_WORDS - {"el", "la", "los", "las"}) else w.capitalize()
                    for i, w in enumerate(words))


def _recency(rec: dict) -> str:
    return rec["updated_at"].isoformat() if rec.get("updated_at") else ""


def pick(domain: str, attr: str, spec: dict, members: list[dict]) -> tuple[object, dict | None, str]:
    """Return (value, winning record, rule) for one attribute."""
    sources = spec.get("sources")
    candidates = [m for m in members if not sources or m["source"] in sources]
    candidates = [m for m in candidates if _value(domain, m, attr, spec.get("valid_only", False)) not in (None, "")]
    if prefer := spec.get("prefer"):
        preferred = [m for m in candidates if all(m.get(k) == v for k, v in prefer.items())]
        candidates = preferred or candidates
    if not candidates:
        return None, None, "no source has a value"

    strategy = spec["strategy"]
    if strategy == "source_priority":
        rank = {s: i for i, s in enumerate(sources)}
        newest_first = sorted(candidates, key=lambda m: (_recency(m), m["record_key"]), reverse=True)
        winner = sorted(newest_first, key=lambda m: rank[m["source"]])[0]
        rule = f"source priority ({', '.join(sources)})"
    elif strategy == "most_recent":
        winner = sorted(candidates, key=lambda m: (_recency(m), m["record_key"]), reverse=True)[0]
        rule = "most recent update"
    elif strategy == "most_frequent":
        counts = Counter(_value(domain, m, attr, True) for m in candidates)
        top = max(counts.values())
        tied = [m for m in candidates if counts[_value(domain, m, attr, True)] == top]
        winner = sorted(tied, key=lambda m: (_recency(m), m["record_key"]), reverse=True)[0]
        rule = f"most frequent ({top} of {len(candidates)} records)"
    else:
        raise ValueError(f"unknown strategy {strategy}")
    if spec.get("valid_only"):
        rule += ", valid values only"
    return _value(domain, winner, attr, spec.get("valid_only", False)), winner, rule


def golden(domain: str, members: list[dict]) -> tuple[dict, list[tuple]]:
    rules = survivorship_rules()[domain]
    values, lineage = {}, []
    groups: dict[str, dict] = {}
    for attr, spec in rules.items():
        group = spec.get("group")
        if group and group in groups:
            # the whole group comes from the record that won the group's first attribute
            winner = groups[group]
            value = _value(domain, winner, attr, spec.get("valid_only", False)) if winner else None
            rule = f"same record as the rest of the {group}"
        else:
            value, winner, rule = pick(domain, attr, spec, members)
            if group:
                groups[group] = winner
        if spec.get("format") == "name_case":
            value = name_case(value)
        values[attr] = value
        lineage.append((attr, None if value is None else str(value),
                        winner["source"] if winner else None, winner["source_id"] if winner else None, rule))
    return values, lineage


def build(con: duckdb.DuckDBPyConnection, domain: str, ids: dict[str, str]) -> None:
    recs = records(con, domain)
    members = defaultdict(list)
    for key, gid in ids.items():
        members[gid].append(recs[key])

    # confidence: the weakest link that holds the golden record together
    weakest = dict(con.execute(f"""
        SELECT g.golden_id, min(CASE WHEN p.rule LIKE 'same_%' OR p.rule LIKE 'steward%' THEN 1.0 ELSE p.score END)
        FROM match.{domain}_pairs p
        JOIN registry.golden_ids g ON g.domain = '{domain}' AND g.record_key = p.left_key
        JOIN registry.golden_ids h ON h.domain = '{domain}' AND h.record_key = p.right_key
        WHERE p.decision = 'match' AND g.golden_id = h.golden_id
        GROUP BY 1""").fetchall())

    attrs = list(survivorship_rules()[domain])
    rows, lineage_rows = [], []
    for gid in sorted(members):
        ms = sorted(members[gid], key=lambda m: m["record_key"])
        values, lineage = golden(domain, ms)
        sources = sorted({m["source"] for m in ms})
        rows.append([gid, *[values[a] for a in attrs], len(ms), len(sources), ", ".join(sources),
                     round(weakest.get(gid, 1.0), 4)])
        lineage_rows += [(gid, *line) for line in lineage]

    con.execute("CREATE SCHEMA IF NOT EXISTS mdm")
    cols = ", ".join(f"{a} VARCHAR" for a in attrs)
    con.execute(f"""CREATE OR REPLACE TABLE mdm.golden_{domain} (
        golden_id VARCHAR PRIMARY KEY, {cols}, record_count INTEGER, source_count INTEGER,
        sources VARCHAR, match_confidence DOUBLE)""")
    insert(con, f"mdm.golden_{domain}", rows)
    con.execute(f"""CREATE OR REPLACE TABLE mdm.{domain}_lineage (
        golden_id VARCHAR, attribute VARCHAR, value VARCHAR, source VARCHAR, source_id VARCHAR, rule VARCHAR)""")
    insert(con, f"mdm.{domain}_lineage", lineage_rows)
    con.execute(f"""CREATE OR REPLACE TABLE mdm.{domain}_xref AS
        SELECT s.source, s.source_id, s.record_key, g.golden_id
        FROM std.{domain} s JOIN registry.golden_ids g ON g.domain = '{domain}' AND g.record_key = s.record_key
        ORDER BY g.golden_id, s.record_key""")
