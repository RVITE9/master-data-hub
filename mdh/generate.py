"""Generate the synthetic source extracts.

The data imitates a consumer goods distributor in Mexico with three
systems that each keep their own copy of customers and products:

  customers: ERP (billing), CRM (sales force) and the B2B ordering app
  products:  ERP (material master), PIM (product information) and a
             wholesaler's catalog feed

First a set of "true" entities is created. Then each system gets its
own view of them, with the defects real systems have: different
spellings and casing, abbreviations, missing fields, typos, stale
addresses, duplicated accounts, the generic tax ID used for walk-in
customers, an accountant's email shared by several clients, wrong
barcode check digits.

The true entity behind every source record is written to data/truth/.
The pipeline never reads it. Only the evaluation does, to measure how
well matching recovered the real entities.

Everything is invented and reproducible (fixed seed).
"""

from __future__ import annotations

import csv
import random
import string
import unicodedata
from datetime import date, timedelta
from pathlib import Path

SEED = 11
TODAY = date(2026, 6, 30)

STATES = {
    # state, ERP code, cities, postal code prefix range
    "Ciudad de México": ("CMX", ["Ciudad de México"], (1, 16)),
    "Estado de México": ("MEX", ["Toluca", "Naucalpan", "Ecatepec", "Tlalnepantla"], (50, 57)),
    "Jalisco": ("JAL", ["Guadalajara", "Zapopan", "Tlaquepaque"], (44, 49)),
    "Nuevo León": ("NLE", ["Monterrey", "San Nicolás de los Garza", "Guadalupe"], (64, 67)),
    "Puebla": ("PUE", ["Puebla", "Cholula", "Tehuacán"], (72, 75)),
    "Guanajuato": ("GUA", ["León", "Irapuato", "Celaya"], (36, 38)),
    "Querétaro": ("QUE", ["Querétaro", "San Juan del Río"], (76, 76)),
    "Yucatán": ("YUC", ["Mérida", "Valladolid"], (97, 97)),
    "Veracruz": ("VER", ["Veracruz", "Xalapa", "Coatzacoalcos"], (91, 96)),
    "Sonora": ("SON", ["Hermosillo", "Ciudad Obregón"], (83, 85)),
}

BUSINESS_TYPES = [
    "Abarrotes", "Minisúper", "Tienda", "Depósito", "Cremería", "Miscelánea",
    "Restaurante", "Bar", "Cenaduría", "Vinos y Licores",
]
COMPANY_TYPES = ["Comercializadora", "Distribuidora", "Grupo Comercial", "Operadora", "Servicios Comerciales"]
NAME_WORDS = [
    "La Esperanza", "El Güero", "Don Pepe", "Santa Rosa", "Los Pinos", "San Judas", "El Sol",
    "La Estrella", "Doña Lupe", "El Porvenir", "La Victoria", "Los Arcos", "El Roble", "La Huerta",
    "San Miguel", "El Faro", "La Palma", "Las Flores", "El Centenario", "La Lomita", "El Mirador",
    "Santa Fe", "La Joya", "El Paraíso", "Los Álamos", "La Providencia", "El Rosario", "Las Brisas",
    "San Pedro", "La Fortuna", "El Nogal", "Los Laureles", "La Cañada", "El Molino", "San Antonio",
    "La Perla", "El Edén", "Los Cedros", "La Primavera", "El Cardenal",
]
FIRST_NAMES = ["José", "María", "Juan", "Guadalupe", "Francisco", "Ana", "Luis", "Rosa", "Carlos", "Patricia",
               "Jorge", "Laura", "Miguel", "Elena", "Alejandro", "Teresa", "Fernando", "Silvia", "Ricardo", "Leticia"]
LAST_NAMES = ["Hernández", "García", "Martínez", "López", "González", "Pérez", "Rodríguez", "Sánchez", "Ramírez",
              "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Jiménez", "Reyes", "Díaz", "Torres", "Gutiérrez", "Ruiz"]
STREETS = ["Hidalgo", "Juárez", "Morelos", "Reforma", "5 de Mayo", "Independencia", "Zaragoza", "Allende",
           "Madero", "Guerrero", "Insurgentes", "Revolución", "Constitución", "Aldama", "Matamoros", "Obregón"]
STREET_TYPES = ["Calle", "Avenida", "Calzada", "Boulevard"]
STREET_ABBR = {"Avenida": "Av.", "Calle": "C.", "Calzada": "Calz.", "Boulevard": "Blvd."}
NEIGHBORHOODS = ["Centro", "Del Valle", "Las Américas", "San Rafael", "Industrial", "Jardines", "Moderna", "Obrera"]
MAIL_DOMAINS = ["correo.example", "mail.example", "negocio.example"]
SEGMENTS = {"Traditional trade": 0.55, "Modern trade": 0.15, "On-premise": 0.25, "Wholesale": 0.05}
GENERIC_RFC = "XAXX010101000"  # the SAT's generic tax ID for customers who don't give one

BRANDS = {
    # brand: (category, [(variant, pack, net value, unit, list price)])
    "Alba": ("Beverages", ["Naranja", "Limón", "Manzana", "Toronja"], [("600 ml", 600, "ml"), ("2 L", 2000, "ml"), ("355 ml", 355, "ml")]),
    "Brisa": ("Beverages", ["Natural", "Mineral", "Limón"], [("1.5 L", 1500, "ml"), ("600 ml", 600, "ml"), ("5 L", 5000, "ml")]),
    "Cerro Azul": ("Snacks", ["Sal", "Chile y Limón", "Queso", "Habanero"], [("45 g", 45, "g"), ("170 g", 170, "g")]),
    "Fogón": ("Snacks", ["Original", "Picante", "Barbecue"], [("100 g", 100, "g"), ("240 g", 240, "g")]),
    "Nube": ("Home care", ["Lavanda", "Limón", "Original"], [("1 L", 1000, "ml"), ("5 L", 5000, "ml")]),
    "Tierra Viva": ("Home care", ["Multiusos", "Cocina", "Baño"], [("750 ml", 750, "ml"), ("1 L", 1000, "ml")]),
    "Molino Real": ("Grocery", ["Arroz", "Frijol Negro", "Frijol Bayo", "Lenteja"], [("1 kg", 1000, "g"), ("500 g", 500, "g")]),
    "Valle Dorado": ("Grocery", ["Aceite", "Atún", "Mayonesa"], [("1 L", 1000, "ml"), ("140 g", 140, "g"), ("390 g", 390, "g")]),
    "Aurora": ("Dairy", ["Leche Entera", "Leche Light", "Yogur Fresa", "Yogur Natural"], [("1 L", 1000, "ml"), ("220 g", 220, "g")]),
    "Pradera": ("Dairy", ["Queso Panela", "Queso Oaxaca", "Crema"], [("400 g", 400, "g"), ("200 g", 200, "g")]),
}
CATEGORY_ES = {"Beverages": "BEBIDAS", "Snacks": "BOTANAS", "Home care": "LIMPIEZA", "Grocery": "ABARROTES", "Dairy": "LACTEOS"}


# ---------------------------------------------------------------- helpers

def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def typo(rng: random.Random, text: str) -> str:
    """One keyboard-style mistake: drop, double or swap a letter."""
    letters = [i for i, c in enumerate(text) if c.isalpha()]
    if len(letters) < 4:
        return text
    i = rng.choice(letters[1:-1])
    kind = rng.random()
    if kind < 0.4:
        return text[:i] + text[i + 1:]
    if kind < 0.7:
        return text[:i] + text[i] + text[i:]
    return text[:i] + text[i + 1] + text[i] + text[i + 2:]


def gtin13(rng: random.Random, used: set[str]) -> str:
    while True:
        body = "750" + "".join(rng.choice(string.digits) for _ in range(9))
        code = body + gtin_check_digit(body)
        if code not in used:
            used.add(code)
            return code


def gtin_check_digit(body: str) -> str:
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body))
    return str((10 - total % 10) % 10)


def rfc_moral(rng: random.Random, name: str, founded: date) -> str:
    letters = "".join(w[0] for w in strip_accents(name).upper().split() if w[0].isalpha())[:3].ljust(3, "X")
    tail = "".join(rng.choice(string.ascii_uppercase[:9] + string.digits) for _ in range(3))
    return f"{letters}{founded:%y%m%d}{tail}"


def rfc_fisica(rng: random.Random, first: str, last1: str, last2: str, born: date) -> str:
    f, l1, l2 = (strip_accents(x).upper() for x in (first, last1, last2))
    vowel = next((c for c in l1[1:] if c in "AEIOU"), "X")
    tail = "".join(rng.choice(string.ascii_uppercase[:9] + string.digits) for _ in range(3))
    return f"{l1[0]}{vowel}{l2[0]}{f[0]}{born:%y%m%d}{tail}"


def phone_formats(rng: random.Random, digits: str, style: str) -> str:
    a, b, c = digits[:2], digits[2:6], digits[6:]
    return {
        "erp": f"{digits[:2]} {digits[2:6]} {digits[6:]}",
        "crm": f"({a}) {b}-{c}",
        "app": f"+52 1 {digits}",
        "plain": digits,
    }[style]


def date_between(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randrange((end - start).days + 1))


# --------------------------------------------------------------- customers

def true_customers(rng: random.Random, n: int) -> list[dict]:
    customers = []
    used_rfc: set[str] = set()
    for i in range(1, n + 1):
        state = rng.choice(list(STATES))
        code, cities, (lo, hi) = STATES[state]
        city = rng.choice(cities)
        is_company = rng.random() < 0.35
        core = rng.choice(NAME_WORDS)
        if is_company:
            trade = f"{rng.choice(BUSINESS_TYPES)} {core}"
            legal = f"{rng.choice(COMPANY_TYPES)} {core}, S.A. de C.V."
            rfc = rfc_moral(rng, legal.split(",")[0], date_between(rng, date(1985, 1, 1), date(2020, 12, 31)))
        else:
            first, l1, l2 = rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES), rng.choice(LAST_NAMES)
            trade = f"{rng.choice(BUSINESS_TYPES)} {core}"
            legal = f"{first} {l1} {l2}"
            rfc = rfc_fisica(rng, first, l1, l2, date_between(rng, date(1955, 1, 1), date(1998, 12, 31)))
        while rfc in used_rfc:
            rfc = rfc[:-1] + rng.choice(string.digits)
        used_rfc.add(rfc)
        street_type = rng.choice(STREET_TYPES)
        street = f"{street_type} {rng.choice(STREETS)} {rng.randint(1, 3500)}"
        postal = f"{rng.randint(lo, hi):02d}{rng.randint(0, 999):03d}"
        moved = rng.random() < 0.12
        customers.append({
            "entity_id": f"T-C{i:05d}",
            "trade_name": trade,
            "legal_name": legal,
            "rfc": rfc,
            "segment": rng.choices(list(SEGMENTS), weights=list(SEGMENTS.values()))[0],
            "street": street,
            "street_type": street_type,
            "neighborhood": rng.choice(NEIGHBORHOODS),
            "postal_code": postal,
            "city": city,
            "state": state,
            "state_code": code,
            "phone": f"{rng.choice(['33', '55', '81', '22', '47', '44', '99', '22'])}{rng.randint(10_000_000, 99_999_999)}",
            "email": None,
            "old_address": None if not moved else {
                "street": f"{rng.choice(STREET_TYPES)} {rng.choice(STREETS)} {rng.randint(1, 3500)}",
                "postal_code": f"{rng.randint(lo, hi):02d}{rng.randint(0, 999):03d}",
            },
        })
    for c in customers:
        slug = strip_accents(c["trade_name"]).lower().replace(" ", "")
        c["email"] = f"{slug}{rng.randint(1, 99)}@{rng.choice(MAIL_DOMAINS)}"
    # An accountant who files for several small clients and gave her own email to all of them.
    shared = "contabilidad.ruiz@despacho.example"
    for c in rng.sample(customers, 6):
        c["email"] = shared
    return customers


def legal_variant(rng: random.Random, legal: str) -> str:
    if ", S.A. de C.V." not in legal:
        return legal.upper() if rng.random() < 0.7 else legal
    base = legal.replace(", S.A. de C.V.", "")
    suffix = rng.choice([", S.A. de C.V.", " SA DE CV", " S.A. DE C.V.", " S. A. DE C. V.", ""])
    return (base + suffix).upper() if rng.random() < 0.8 else base + suffix


def trade_variant(rng: random.Random, trade: str) -> str:
    name = trade
    if rng.random() < 0.25:
        name = name.replace("Abarrotes", rng.choice(["Abts.", "Abarr.", "Abarrotes"]))
        name = name.replace("Minisúper", rng.choice(["Mini Super", "Minisuper", "Mini-Súper"]))
        name = name.replace("Miscelánea", "Misc.")
    if rng.random() < 0.15:
        # drop the business type: "La Esperanza" instead of "Abarrotes La Esperanza"
        kind = next((b for b in BUSINESS_TYPES if name.startswith(b)), None)
        name = name[len(kind):].strip() if kind else name
    if rng.random() < 0.10:
        name = typo(rng, name)
    if rng.random() < 0.3:
        name = strip_accents(name)
    return rng.choice([name, name.upper(), name.lower()]) if rng.random() < 0.4 else name


def street_variant(rng: random.Random, street: str, street_type: str) -> str:
    if rng.random() < 0.5:
        street = street.replace(street_type, STREET_ABBR[street_type], 1)
    if rng.random() < 0.3:
        street = strip_accents(street).upper()
    if rng.random() < 0.06:
        street = typo(rng, street)
    return street


def customer_sources(rng: random.Random, truth: list[dict]) -> dict[str, list[dict]]:
    erp, crm, app = [], [], []
    xref = []
    erp_no, crm_no, app_no = 1_000_000, 1, 1

    for c in truth:
        address = c
        stale = c["old_address"]

        if rng.random() < 0.72:
            # ERP: billing master. Legal name, tax ID, structured address.
            copies = 2 if rng.random() < 0.02 else 1  # a second sold-to opened by mistake
            for _ in range(copies):
                erp_no += rng.randint(1, 7)
                use_old = stale and rng.random() < 0.6
                street = stale["street"] if use_old else address["street"]
                postal = stale["postal_code"] if use_old else address["postal_code"]
                rfc = c["rfc"]
                r = rng.random()
                if r < 0.05:
                    rfc = GENERIC_RFC
                elif r < 0.08:
                    rfc = typo(rng, rfc) if rng.random() < 0.5 else rfc[:-1]
                elif r < 0.11:
                    rfc = ""
                row = {
                    "customer_no": str(erp_no),
                    "legal_name": legal_variant(rng, c["legal_name"]),
                    "rfc": rfc.lower() if rfc and rng.random() < 0.05 else rfc,
                    "street": street_variant(rng, street, c["street_type"]) if not use_old else street,
                    "postal_code": postal if rng.random() > 0.03 else postal.lstrip("0") or postal,
                    "city": c["city"].upper() if rng.random() < 0.6 else c["city"],
                    "state_code": c["state_code"],
                    "phone": phone_formats(rng, c["phone"], "erp") if rng.random() > 0.15 else "",
                    "changed_on": (date_between(rng, date(2019, 1, 1), date(2023, 12, 31)) if use_old
                                   else date_between(rng, date(2022, 1, 1), TODAY)).isoformat(),
                }
                erp.append(row)
                xref.append(("erp", row["customer_no"], c["entity_id"]))

        if rng.random() < 0.62:
            # CRM: accounts created by sales reps. Trade name, free-text address, contact email.
            copies = 2 if rng.random() < 0.05 else 1
            for _ in range(copies):
                crm_no += rng.randint(1, 5)
                use_old = stale and rng.random() < 0.3
                street = stale["street"] if use_old else c["street"]
                postal = stale["postal_code"] if use_old else c["postal_code"]
                addr = f"{street_variant(rng, street, c['street_type'])}, Col. {c['neighborhood']}, {c['city']}"
                if rng.random() < 0.8:
                    addr += f", CP {postal}"
                row = {
                    "account_id": f"001A{crm_no:06d}",
                    "account_name": trade_variant(rng, c["trade_name"]),
                    "rfc": c["rfc"] if rng.random() < 0.3 else "",
                    "segment": c["segment"],
                    "contact_email": c["email"] if rng.random() < 0.75 else "",
                    "phone": phone_formats(rng, c["phone"], rng.choice(["crm", "plain"])) if rng.random() < 0.8 else "",
                    "address": addr,
                    "state": c["state"] if rng.random() < 0.7 else strip_accents(c["state"]),
                    "last_modified": (date_between(rng, date(2020, 1, 1), date(2023, 12, 31)) if use_old
                                      else date_between(rng, date(2023, 6, 1), TODAY)).isoformat() + "T10:00:00",
                }
                crm.append(row)
                xref.append(("crm", row["account_id"], c["entity_id"]))

        if rng.random() < 0.35:
            # Ordering app: self sign-up by the store owner. Store name as typed, mobile, email.
            app_no += rng.randint(1, 3)
            name = trade_variant(rng, c["trade_name"])
            if rng.random() < 0.5:
                name = name.lower()
            row = {
                "user_id": f"u{app_no:06d}",
                "store_name": name,
                "email": c["email"].upper() if rng.random() < 0.1 else c["email"],
                "mobile": phone_formats(rng, c["phone"], "app"),
                "postal_code": c["postal_code"],
                "signup_at": date_between(rng, date(2024, 1, 1), TODAY).isoformat() + "T18:30:00",
            }
            app.append(row)
            xref.append(("app", row["user_id"], c["entity_id"]))

    return {"erp_customers": erp, "crm_accounts": crm, "app_users": app, "_xref": xref}


# ---------------------------------------------------------------- products

def true_products(rng: random.Random) -> list[dict]:
    used: set[str] = set()
    products = []
    n = 0
    for brand, (category, variants, packs) in BRANDS.items():
        for variant in variants:
            for pack, value, unit in packs:
                if rng.random() < 0.15:
                    continue  # not every combination is sold
                n += 1
                products.append({
                    "entity_id": f"T-P{n:04d}",
                    "brand": brand,
                    "category": category,
                    "variant": variant,
                    "pack": pack,
                    "net_value": value,
                    "net_unit": unit,
                    "gtin": gtin13(rng, used),
                })
    return products


def erp_description(p: dict) -> str:
    pack = p["pack"].replace(" ", "").upper()
    words = strip_accents(f"{p['brand']} {p['variant']}").upper()
    words = words.replace("LIMON", "LIM").replace("NATURAL", "NAT").replace("MULTIUSOS", "MULTIUS")
    return f"{words} {pack}"


def product_sources(rng: random.Random, truth: list[dict]) -> dict[str, list[dict]]:
    erp, pim, dist = [], [], []
    xref = []
    mat = 100_000
    for p in truth:
        if rng.random() < 0.9:
            mat += rng.randint(1, 9)
            gtin = p["gtin"]
            r = rng.random()
            if r < 0.03:
                gtin = gtin[:-1] + str((int(gtin[-1]) + rng.randint(1, 9)) % 10)  # wrong check digit
            elif r < 0.07:
                gtin = ""
            row = {
                "material": f"MAT-{mat}",
                "description": erp_description(p),
                "gtin": gtin,
                "category_code": CATEGORY_ES[p["category"]],
                "net_content": f"{p['net_value']} {p['net_unit'].upper()}",
                "status": "ACTIVE",
                "changed_on": date_between(rng, date(2021, 1, 1), TODAY).isoformat(),
            }
            erp.append(row)
            xref.append(("erp", row["material"], p["entity_id"]))
            if rng.random() < 0.03:
                # an old material code kept alive for a promotion
                mat += 1
                old = dict(row, material=f"MAT-{mat}", status="BLOCKED", description=row["description"] + " PROMO")
                erp.append(old)
                xref.append(("erp", old["material"], p["entity_id"]))

        if rng.random() < 0.8:
            row = {
                "product_id": f"PIM-{len(pim) + 1:05d}",
                "product_name": f"{p['brand']} {p['variant']} {p['pack']}",
                "brand": p["brand"],
                "category": p["category"],
                "gtin": p["gtin"],
                "net_content_value": p["net_value"],
                "net_content_unit": p["net_unit"],
                "updated_at": date_between(rng, date(2024, 1, 1), TODAY).isoformat() + "T09:00:00",
            }
            pim.append(row)
            xref.append(("pim", row["product_id"], p["entity_id"]))

        if rng.random() < 0.55:
            kind = {"Beverages": "Bebida", "Snacks": "Botana", "Home care": "Limpiador",
                    "Grocery": "", "Dairy": ""}[p["category"]]
            pack = p["pack"].replace(" ", "") if rng.random() < 0.5 else p["pack"].replace(" ", "").lower()
            desc = f"{kind} {p['brand']} {p['variant']} {pack}".strip()
            if rng.random() < 0.15:
                desc = typo(rng, desc)
            ean = p["gtin"]
            r = rng.random()
            if r < 0.15:
                ean = ""
            elif r < 0.2:
                ean = "0" + ean  # padded to 14 digits by the wholesaler's system
            row = {
                "dist_code": f"D{rng.randint(10_000, 99_999)}",
                "descripcion": desc,
                "ean": ean,
                "linea": CATEGORY_ES[p["category"]].title(),
            }
            dist.append(row)
            xref.append(("dist", row["dist_code"], p["entity_id"]))
    return {"erp_materials": erp, "pim_products": pim, "dist_catalog": dist, "_xref": xref}


# ------------------------------------------------------------------- write

def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate(data_dir: Path, n_customers: int = 1500) -> None:
    rng = random.Random(SEED)
    customers = true_customers(rng, n_customers)
    cust = customer_sources(rng, customers)
    products = true_products(rng)
    prod = product_sources(rng, products)

    for name, rows in {**cust, **prod}.items():
        if not name.startswith("_"):
            _write(data_dir / "sources" / f"{name}.csv", rows)

    truth = [{"domain": "customer", "source": s, "source_id": i, "entity_id": e} for s, i, e in cust["_xref"]]
    truth += [{"domain": "product", "source": s, "source_id": i, "entity_id": e} for s, i, e in prod["_xref"]]
    _write(data_dir / "truth" / "entities.csv", truth)


if __name__ == "__main__":
    from mdh import DATA

    generate(DATA)
    print(f"Wrote source extracts to {DATA / 'sources'}")
