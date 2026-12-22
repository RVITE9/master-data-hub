"""Standardize source records into one shape per domain.

Each source keeps its own column names and habits. Standardization maps
them to a common record, cleans each value and records whether it is
valid. Nothing is thrown away: an invalid tax ID is kept, flagged, and
left out of matching and survivorship.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from functools import lru_cache

import yaml

from mdh import CONFIG

RFC_PATTERN = re.compile(r"^[A-ZÑ&]{3,4}(\d{2})(\d{2})(\d{2})[A-Z0-9]{3}$")
EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
CONTENT_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*(ML|L|G|KG)\b")


@lru_cache
def rules() -> dict:
    return yaml.safe_load((CONFIG / "standardization.yml").read_text(encoding="utf-8"))


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def clean_text(text: str | None) -> str:
    """Upper case, no accents, punctuation as spaces, single spaces."""
    if not text:
        return ""
    text = strip_accents(text).upper().replace("Ñ", "N")
    text = re.sub(r"[^A-Z0-9& ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _replace_phrases(text: str, mapping: dict[str, str]) -> str:
    for old in sorted(mapping, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(old)}\b", mapping[old], text)
    return text


def name_key(name: str | None) -> str:
    """Comparable form of a business name: no legal suffix, abbreviations expanded."""
    text = clean_text(name)
    for suffix in sorted(rules()["legal_suffixes"], key=len, reverse=True):
        text = re.sub(rf"\b{suffix}$", "", text).strip()
    return _replace_phrases(text, rules()["name_abbreviations"])


def core_key(key: str) -> str:
    """What is left of a name key once the kind of business and stopwords are gone."""
    text = key
    for word in sorted(rules()["business_words"], key=len, reverse=True):
        text = re.sub(rf"\b{word}\b", " ", text)
    tokens = [t for t in text.split() if t not in rules()["stopwords"]]
    return " ".join(tokens)


def business_type(key: str) -> str | None:
    """The kind of business a name says it is ('ABARROTES', 'BAR'), if any."""
    for word in sorted(rules()["business_words"], key=len, reverse=True):
        if re.search(rf"\b{word}\b", key):
            return word
    return None


def name_kind(raw_name: str | None, source: str) -> str:
    """company, person or trade. A person's legal name can't be compared with a store name."""
    key = clean_text(raw_name)
    if source != "erp":
        return "trade"
    has_suffix = any(re.search(rf"\b{s}$", key) for s in rules()["legal_suffixes"])
    has_company_word = any(re.search(rf"\b{w}\b", key) for w in rules()["company_words"])
    return "company" if has_suffix or has_company_word else "person"


def tax_id(value: str | None) -> tuple[str | None, bool]:
    """RFC in upper case and whether it can be used as an identifier."""
    if not value or not value.strip():
        return None, False
    rfc = value.strip().upper()
    m = RFC_PATTERN.match(rfc)
    if not m or rfc in rules()["generic_tax_ids"]:
        return rfc, False
    _, month, day = (int(x) for x in m.groups())
    try:
        date(2000, month, day)
    except ValueError:
        return rfc, False
    return rfc, True


def phone(value: str | None) -> tuple[str | None, bool]:
    """Ten digits, the national format in Mexico."""
    digits = re.sub(r"\D", "", value or "")
    if not digits:
        return None, False
    if len(digits) == 13 and digits.startswith("521"):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("52"):
        digits = digits[2:]
    return digits, len(digits) == 10


def email(value: str | None) -> tuple[str | None, bool]:
    if not value or not value.strip():
        return None, False
    v = value.strip().lower()
    return v, bool(EMAIL_PATTERN.match(v))


def postal_code(value: str | None) -> tuple[str | None, bool]:
    digits = re.sub(r"\D", "", value or "")
    if not digits:
        return None, False
    if len(digits) == 4:
        digits = "0" + digits  # leading zero lost when the column was read as a number
    return digits, len(digits) == 5


def street(value: str | None) -> str | None:
    """Street with its type spelled one way: 'Av. Juárez 120' and 'AVENIDA JUAREZ 120' agree."""
    text = clean_text(value)
    if not text:
        return None
    first, _, rest = text.partition(" ")
    canonical = rules()["street_types"].get(first)
    return f"{canonical} {rest}".strip() if canonical else text


def place(value: str | None) -> str | None:
    """Cities and states in title case with their accents, as in the reference list."""
    if not value:
        return None
    wanted = clean_text(value)
    for state in rules()["states"].values():
        if clean_text(state) == wanted:
            return state
    return value.strip().title()


def state_from_code(code: str | None) -> str | None:
    return rules()["states"].get((code or "").strip().upper())


def parse_crm_address(text: str | None) -> dict:
    """'Av. Juárez 12, Col. Centro, Guadalajara, CP 44100' into its parts."""
    out = {"street": None, "neighborhood": None, "city": None, "postal_code": None}
    if not text:
        return out
    parts = [p.strip() for p in text.split(",")]
    out["street"] = parts[0]
    for p in parts[1:]:
        if p.upper().startswith("COL"):
            out["neighborhood"] = p.split(" ", 1)[1] if " " in p else None
        elif re.match(r"^CP\s*\d", p.upper()):
            out["postal_code"] = p
        elif out["city"] is None:
            out["city"] = p
    return out


# ------------------------------------------------------------------ products

def gtin(value: str | None) -> tuple[str | None, bool]:
    """GTIN-13 with a correct check digit. A 14-digit code with a leading zero is the same item."""
    digits = re.sub(r"\D", "", value or "")
    if not digits:
        return None, False
    if len(digits) == 14 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) != 13:
        return digits, False
    body, check = digits[:-1], int(digits[-1])
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body))
    return digits, (10 - total % 10) % 10 == check


def net_content(text: str | None) -> str | None:
    """'2L', '2 L', '2000 ML' all become '2000 ml'; grams likewise."""
    if not text:
        return None
    m = CONTENT_PATTERN.search(strip_accents(str(text)).upper().replace(",", "."))
    if not m:
        return None
    value, unit = float(m.group(1)), m.group(2)
    if unit == "L":
        value, unit = value * 1000, "ML"
    elif unit == "KG":
        value, unit = value * 1000, "G"
    return f"{value:g} {unit.lower()}"


def product_key(description: str | None, brands: list[str]) -> tuple[str, str | None]:
    """Description without brand, pack size or filler words, and the brand found in it."""
    text = clean_text(description)
    found = None
    for b in sorted(brands, key=len, reverse=True):
        if re.search(rf"\b{clean_text(b)}\b", text):
            found = b
            text = re.sub(rf"\b{clean_text(b)}\b", " ", text)
            break
    text = re.sub(r"\b\d+(?:\s\d+)?\s?(ML|L|G|KG)\b", " ", text)
    text = re.sub(r"\b\d+(ML|L|G|KG)\b", " ", text)
    text = _replace_phrases(text, rules()["product_abbreviations"])
    tokens = [t for t in text.split() if t not in rules()["product_noise_words"]]
    return " ".join(tokens), found


def category(value: str | None) -> str | None:
    return rules()["categories"].get(clean_text(value))


def state_from_postal_code(code: str | None) -> str | None:
    if not code or len(code) != 5:
        return None
    prefix = int(code[:2])
    for state, (lo, hi) in rules()["postal_prefixes"].items():
        if lo <= prefix <= hi:
            return state
    return None
