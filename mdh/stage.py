"""Load the source extracts as received (raw) and build the standardized layer (std)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import duckdb
import yaml

from mdh import CONFIG
from mdh.db import insert
from mdh import standardize as s

CUSTOMER_COLUMNS = [
    "record_key", "source", "source_id", "legal_name", "trade_name", "name_key", "core_key", "business_type", "name_kind",
    "tax_id", "tax_id_valid", "email", "email_valid", "phone", "phone_valid", "street", "street_key",
    "postal_code", "postal_code_valid", "city", "state", "segment", "status", "updated_at",
]
PRODUCT_COLUMNS = [
    "record_key", "source", "source_id", "product_name", "product_key", "brand", "category",
    "gtin", "gtin_valid", "net_content", "status", "updated_at",
]


def domains() -> dict:
    return yaml.safe_load((CONFIG / "domains.yml").read_text(encoding="utf-8"))


def load_raw(con: duckdb.DuckDBPyConnection, sources_dir: Path) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for domain, spec in domains().items():
        for source, src in spec["sources"].items():
            path = (sources_dir / src["file"]).as_posix()
            con.execute(
                f"CREATE OR REPLACE TABLE raw.{domain}_{source} AS "
                f"SELECT * FROM read_csv(?, header = true, all_varchar = true)",
                [path],
            )


def _rows(con: duckdb.DuckDBPyConnection, table: str) -> list[dict]:
    cur = con.execute(f"SELECT * FROM {table}")
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def _ts(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _customer(source: str, source_id: str, *, legal=None, trade=None, rfc=None, mail=None, tel=None,
              street=None, cp=None, city=None, state=None, segment=None, updated=None) -> dict:
    raw_name = legal or trade
    key = s.name_key(raw_name)
    tax, tax_ok = s.tax_id(rfc)
    em, em_ok = s.email(mail)
    ph, ph_ok = s.phone(tel)
    pc, pc_ok = s.postal_code(cp)
    return {
        "record_key": f"{source}:{source_id}",
        "source": source,
        "source_id": source_id,
        "legal_name": legal.strip() if legal else None,
        "trade_name": trade.strip() if trade else None,
        "name_key": key,
        "core_key": s.core_key(key),
        "business_type": s.business_type(key),
        "name_kind": s.name_kind(raw_name, source),
        "tax_id": tax, "tax_id_valid": tax_ok,
        "email": em, "email_valid": em_ok,
        "phone": ph, "phone_valid": ph_ok,
        "street": street.strip() if street else None,
        "street_key": s.street(street),
        "postal_code": pc, "postal_code_valid": pc_ok,
        "city": s.place(city),
        "state": state or s.state_from_postal_code(pc if pc_ok else None),
        "segment": segment or None,
        "status": "ACTIVE",
        "updated_at": _ts(updated),
    }


def customers(con: duckdb.DuckDBPyConnection) -> list[dict]:
    out = []
    for r in _rows(con, "raw.customer_erp"):
        out.append(_customer(
            "erp", r["customer_no"], legal=r["legal_name"], rfc=r["rfc"], tel=r["phone"], street=r["street"],
            cp=r["postal_code"], city=r["city"], state=s.state_from_code(r["state_code"]), updated=r["changed_on"]))
    for r in _rows(con, "raw.customer_crm"):
        addr = s.parse_crm_address(r["address"])
        out.append(_customer(
            "crm", r["account_id"], trade=r["account_name"], rfc=r["rfc"], mail=r["contact_email"], tel=r["phone"],
            street=addr["street"], cp=addr["postal_code"], city=addr["city"], state=s.place(r["state"]),
            segment=r["segment"], updated=r["last_modified"]))
    for r in _rows(con, "raw.customer_app"):
        out.append(_customer(
            "app", r["user_id"], trade=r["store_name"], mail=r["email"], tel=r["mobile"], cp=r["postal_code"],
            updated=r["signup_at"]))
    return out


def products(con: duckdb.DuckDBPyConnection) -> list[dict]:
    pim = _rows(con, "raw.product_pim")
    brands = sorted({r["brand"] for r in pim})  # the PIM owns the brand list

    def build(source, source_id, name, brand=None, cat=None, code=None, content=None, status="ACTIVE", updated=None):
        key, found = s.product_key(name, brands)
        g, g_ok = s.gtin(code)
        return {
            "record_key": f"{source}:{source_id}", "source": source, "source_id": source_id,
            "product_name": name.strip(), "product_key": key, "brand": brand or found,
            "category": s.category(cat), "gtin": g, "gtin_valid": g_ok,
            "net_content": s.net_content(content or name), "status": status, "updated_at": _ts(updated),
        }

    out = [build("pim", r["product_id"], r["product_name"], r["brand"], r["category"], r["gtin"],
                 f"{r['net_content_value']} {r['net_content_unit']}", updated=r["updated_at"]) for r in pim]
    out += [build("erp", r["material"], r["description"], None, r["category_code"], r["gtin"], r["net_content"],
                  r["status"], r["changed_on"]) for r in _rows(con, "raw.product_erp")]
    out += [build("dist", r["dist_code"], r["descripcion"], None, r["linea"], r["ean"])
            for r in _rows(con, "raw.product_dist")]
    return out


def write(con: duckdb.DuckDBPyConnection, table: str, columns: list[str], rows: list[dict], types: dict) -> None:
    cols = ", ".join(f"{c} {types.get(c, 'VARCHAR')}" for c in columns)
    con.execute(f"CREATE OR REPLACE TABLE {table} ({cols})")
    insert(con, table, [[r[c] for c in columns] for r in rows])


def build_std(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS std")
    flags = {c: "BOOLEAN" for c in ("tax_id_valid", "email_valid", "phone_valid", "postal_code_valid", "gtin_valid")}
    write(con, "std.customer", CUSTOMER_COLUMNS, customers(con), {**flags, "updated_at": "TIMESTAMP"})
    write(con, "std.product", PRODUCT_COLUMNS, products(con), {**flags, "updated_at": "TIMESTAMP"})
