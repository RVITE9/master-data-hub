"""Find candidate pairs, score them, and decide which records are the same entity.

The rules live in config/match_rules.yml. This module only applies them:
blocking, deterministic rules, the weighted comparison, conflicts and the
steward decisions. Every pair keeps the evidence behind its decision in
match.<domain>_pairs, so any golden record can be explained.
"""

from __future__ import annotations

import json
from functools import lru_cache
from collections import Counter, defaultdict
from itertools import combinations

import duckdb
import yaml

from mdh import CONFIG
from mdh.db import insert
from mdh.similarity import jaro_winkler, street_similarity, token_similarity

KEY_ATTR = {"customer": "tax_id", "product": "gtin"}


@lru_cache
def match_rules() -> dict:
    return yaml.safe_load((CONFIG / "match_rules.yml").read_text(encoding="utf-8"))


def steward_decisions() -> list[dict]:
    data = yaml.safe_load((CONFIG / "steward_decisions.yml").read_text(encoding="utf-8")) or {}
    return data.get("decisions") or []


def records(con: duckdb.DuckDBPyConnection, domain: str) -> dict[str, dict]:
    cur = con.execute(f"SELECT * FROM std.{domain} ORDER BY record_key")
    cols = [d[0] for d in cur.description]
    return {r[0]: dict(zip(cols, r)) for r in cur.fetchall()}


# ------------------------------------------------------------------ values

def usable(rec: dict, attr: str) -> str | None:
    """A value that can be used as evidence: present and, where checked, valid."""
    value = rec.get(attr)
    flag = rec.get(f"{attr}_valid")
    if value in (None, ""):
        return None
    if flag is False:
        return None
    return value


def shared_contacts(recs: dict[str, dict], max_names: int) -> set[tuple[str, str]]:
    """Emails and phones used by several differently named businesses.

    An accountant who files for six small clients, or a franchise call
    center, puts the same contact on unrelated customers. Those values say
    nothing about who is who, so they are left out of blocking and scoring.
    """
    names = defaultdict(set)
    for r in recs.values():
        if r.get("name_kind") == "person" or not r.get("core_key"):
            continue
        for attr in ("email", "phone"):
            v = usable(r, attr)
            if v:
                names[(attr, v)].add(r["core_key"])
    return {k for k, n in names.items() if len(n) > max_names}


def blocking_keys(domain: str, rec: dict, shared: set) -> list[str]:
    keys = []
    for block in match_rules()[domain]["blocking"]:
        if block == "name_block":
            core = rec["core_key"].replace(" ", "")
            if core and rec.get("state"):
                keys.append(f"name:{core[:6]}|{rec['state']}")
        elif block == "brand_content":
            if rec.get("brand") and rec.get("net_content"):
                keys.append(f"bc:{rec['brand']}|{rec['net_content']}")
        else:
            v = usable(rec, block)
            if v and (block, v) not in shared:
                keys.append(f"{block}:{v}")
    return keys


def candidate_pairs(domain: str, recs: dict[str, dict], shared: set) -> set[tuple[str, str]]:
    blocks = defaultdict(list)
    for key, rec in recs.items():
        for b in blocking_keys(domain, rec, shared):
            blocks[b].append(key)
    pairs = set()
    for members in blocks.values():
        pairs.update(combinations(sorted(members), 2))
    return pairs


# ---------------------------------------------------------------- compare

def compare_names(a: dict, b: dict) -> float | None:
    """Similarity of two business names, or None when they can't be compared.

    The distinctive part of the name (the core) carries most of the weight.
    When the two names describe different kinds of business, a shared core
    is weaker evidence: 'Bar La Providencia' and 'Cremería La Providencia'
    are probably two places.
    """
    kinds = {a["name_kind"], b["name_kind"]}
    if "person" in kinds and kinds != {"person"}:
        return None  # a person's legal name says nothing about the name of their store
    if not a["name_key"] or not b["name_key"]:
        return None
    core = token_similarity(a["core_key"], b["core_key"]) if a["core_key"] and b["core_key"] else 0.0
    if kinds == {"company", "trade"}:
        return core * 0.95  # 'Comercializadora El Faro' vs 'Vinos y Licores El Faro'
    ta, tb = a["business_type"], b["business_type"]
    if ta and tb and ta != tb:
        return core * 0.8
    if ta != tb:
        core *= 0.95  # one name leaves the kind of business out
    return max(jaro_winkler(a["name_key"], b["name_key"]), core)


def compare(domain: str, feature: str, how: str, a: dict, b: dict, shared: set) -> float | None:
    if how == "name":
        return compare_names(a, b)
    attr = {"street": "street_key", "description": "product_key"}.get(feature, feature)
    va, vb = usable(a, attr), usable(b, attr)
    if va is None or vb is None:
        return None
    if feature in ("email", "phone") and ((feature, va) in shared or (feature, vb) in shared):
        return None
    if how == "exact":
        return 1.0 if va == vb else 0.0
    if how == "fuzzy":
        return street_similarity(va, vb) if feature == "street" else jaro_winkler(va, vb)
    if how == "tokens":
        return token_similarity(va, vb)
    raise ValueError(f"unknown comparison {how}")


def score_pair(domain: str, a: dict, b: dict, shared: set) -> dict:
    rules = match_rules()[domain]
    key = KEY_ATTR[domain]
    ka, kb = usable(a, key), usable(b, key)

    features, total, evidence, agreeing, contradicting = {}, 0.0, 0.0, 0, 0
    for name, spec in rules["features"].items():
        sim = compare(domain, name, spec["compare"], a, b, shared)
        features[name] = None if sim is None else round(sim, 3)
        if sim is None:
            continue
        total += spec["weight"] * sim
        evidence += spec["weight"]
        if sim >= rules.get("agreement", {}).get(name, 1.0):
            agreeing += 1
        elif sim < 0.5:
            contradicting += 1
    score = total / evidence if evidence else 0.0

    if ka and kb and ka == kb:
        decision, rule = "match", rules["deterministic"][0]["name"]
    elif ka and kb and ka != kb:
        decision, rule = "no_match", f"conflict_{key}"
    elif evidence < rules["min_evidence_weight"]["review"]:
        decision, rule = "no_match", "not_enough_evidence"
    elif (score >= rules["thresholds"]["auto_match"] and agreeing >= rules["min_agreeing_features"]
          and evidence >= rules["min_evidence_weight"]["auto_match"]):
        decision, rule = "match", "scored"
    elif score >= rules["thresholds"]["review"] and (agreeing >= 2 or (agreeing == 1 and not contradicting)):
        decision, rule = "review", "scored"
    else:
        decision, rule = "no_match", "scored"

    return {
        "left_key": a["record_key"], "right_key": b["record_key"], "score": round(score, 4),
        "evidence_weight": round(evidence, 2), "agreeing_features": agreeing,
        "features": json.dumps(features), "decision": decision, "rule": rule,
    }


def apply_steward_decisions(domain: str, pairs: dict[tuple[str, str], dict]) -> None:
    for d in steward_decisions():
        if d.get("domain") != domain:
            continue
        key = tuple(sorted((d["left"], d["right"])))
        row = pairs.setdefault(key, {
            "left_key": key[0], "right_key": key[1], "score": None, "evidence_weight": None,
            "agreeing_features": None, "features": "{}",
        })
        row["decision"] = "match" if d["decision"] == "match" else "no_match"
        row["rule"] = f"steward: {d.get('reason', '')}".strip()


# ---------------------------------------------------------------- cluster

def cluster(domain: str, recs: dict[str, dict], pairs: dict[tuple[str, str], dict]) -> tuple[dict[str, str], list[dict]]:
    """Union the matched pairs, strongest first, never joining two different key values."""
    key = KEY_ATTR[domain]
    parent = {k: k for k in recs}
    keys = {k: ({usable(r, key)} - {None}) for k, r in recs.items()}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    blocked = []
    matches = [p for p in pairs.values() if p["decision"] == "match"]
    order = sorted(matches, key=lambda p: (not p["rule"].startswith("steward"), p["rule"] == "scored",
                                           -(p["score"] or 0), p["left_key"], p["right_key"]))
    for p in order:
        ra, rb = find(p["left_key"]), find(p["right_key"])
        if ra == rb:
            continue
        if len(keys[ra] | keys[rb]) > 1:
            blocked.append({**p, "reason": f"would join different {key} values"})
            continue
        small, big = sorted((ra, rb))
        parent[big] = small
        keys[small] |= keys.pop(big)
    return {k: find(k) for k in recs}, blocked


def run(con: duckdb.DuckDBPyConnection, domain: str) -> dict[str, str]:
    """Score, decide and cluster. Returns record_key -> cluster representative."""
    recs = records(con, domain)
    shared = shared_contacts(recs, match_rules()[domain].get("max_names_per_contact", 10**6))
    pairs = {}
    for left, right in sorted(candidate_pairs(domain, recs, shared)):
        pairs[(left, right)] = score_pair(domain, recs[left], recs[right], shared)
    apply_steward_decisions(domain, pairs)
    clusters, blocked = cluster(domain, recs, pairs)

    con.execute("CREATE SCHEMA IF NOT EXISTS match")
    con.execute(f"""CREATE OR REPLACE TABLE match.{domain}_pairs (
        left_key VARCHAR, right_key VARCHAR, score DOUBLE, evidence_weight DOUBLE,
        agreeing_features INTEGER, features JSON, decision VARCHAR, rule VARCHAR)""")
    cols = ["left_key", "right_key", "score", "evidence_weight", "agreeing_features", "features", "decision", "rule"]
    insert(con, f"match.{domain}_pairs", [[p[c] for c in cols] for p in pairs.values()])
    con.execute(f"CREATE OR REPLACE TABLE match.{domain}_blocked (left_key VARCHAR, right_key VARCHAR, rule VARCHAR, reason VARCHAR)")
    insert(con, f"match.{domain}_blocked", [[b["left_key"], b["right_key"], b["rule"], b["reason"]] for b in blocked])
    con.execute(f"CREATE OR REPLACE TABLE match.{domain}_shared_contacts (attribute VARCHAR, value VARCHAR)")
    insert(con, f"match.{domain}_shared_contacts", sorted(shared))
    return clusters
