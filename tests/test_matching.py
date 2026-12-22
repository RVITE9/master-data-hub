"""The match rules on hand-made pairs, without running the pipeline."""

from mdh.matching import cluster, score_pair
from mdh.similarity import jaro_winkler, street_similarity, token_similarity


def customer(key, **kw):
    base = {
        "record_key": key, "source": key.split(":")[0], "source_id": key.split(":")[1],
        "name_key": "", "core_key": "", "business_type": None, "name_kind": "trade",
        "tax_id": None, "tax_id_valid": False, "email": None, "email_valid": False,
        "phone": None, "phone_valid": False, "street_key": None, "postal_code": None, "postal_code_valid": False,
    }
    base.update(kw)
    return base


def test_similarity_helpers():
    assert jaro_winkler("MARTHA", "MARHTA") > 0.95
    assert token_similarity("FRIJOL NEGRO", "FRIJOL BAYO") == 0.5
    assert token_similarity("NARANJA", "NARANAJ") == 1.0
    assert street_similarity("AV JUAREZ 120", "AV JUAREZ 1200") == 0.0  # different house numbers


def test_same_rfc_is_a_match():
    a = customer("erp:1", tax_id="CEF191127515", tax_id_valid=True)
    b = customer("crm:1", tax_id="CEF191127515", tax_id_valid=True)
    assert score_pair("customer", a, b, set())["rule"] == "same_tax_id"


def test_generic_rfc_is_not_evidence():
    a = customer("erp:1", tax_id="XAXX010101000", tax_id_valid=False, name_key="BAR EL SOL", core_key="SOL")
    b = customer("erp:2", tax_id="XAXX010101000", tax_id_valid=False, name_key="TIENDA LA PERLA", core_key="PERLA")
    assert score_pair("customer", a, b, set())["decision"] == "no_match"


def test_different_rfcs_never_match():
    common = dict(name_key="ABARROTES LA ESPERANZA", core_key="ESPERANZA", business_type="ABARROTES",
                  phone="5512345678", phone_valid=True)
    a = customer("erp:1", tax_id="CEF191127515", tax_id_valid=True, **common)
    b = customer("erp:2", tax_id="GOA910503739", tax_id_valid=True, **common)
    result = score_pair("customer", a, b, set())
    assert result["decision"] == "no_match" and result["rule"] == "conflict_tax_id"


def test_shared_email_is_not_evidence():
    shared = {("email", "contabilidad@despacho.example")}
    a = customer("crm:1", email="contabilidad@despacho.example", email_valid=True,
                 name_key="BAR EL SOL", core_key="SOL", business_type="BAR")
    b = customer("crm:2", email="contabilidad@despacho.example", email_valid=True,
                 name_key="TIENDA LA PERLA", core_key="PERLA", business_type="TIENDA")
    result = score_pair("customer", a, b, shared)
    assert '"email": null' in result["features"]
    assert result["decision"] == "no_match"


def test_store_and_owner_match_on_phone_and_address():
    """The ERP has the owner's legal name, the app the store's name: the name can't be compared."""
    a = customer("erp:1", name_key="LAURA VAZQUEZ LOPEZ", core_key="LAURA VAZQUEZ LOPEZ", name_kind="person",
                 phone="3312345678", phone_valid=True, postal_code="44100", postal_code_valid=True)
    b = customer("app:1", name_key="TIENDA EL SOL", core_key="SOL", business_type="TIENDA",
                 phone="3312345678", phone_valid=True, postal_code="44100", postal_code_valid=True)
    result = score_pair("customer", a, b, set())
    assert '"name": null' in result["features"]
    assert result["decision"] == "match"


def test_same_name_alone_goes_to_review_not_merge():
    a = customer("app:1", name_key="DONA LUPE", core_key="DONA LUPE")
    b = customer("crm:1", name_key="DONA LUPE", core_key="DONA LUPE")
    assert score_pair("customer", a, b, set())["decision"] == "review"


def test_same_name_different_address_is_kept_apart():
    common = dict(core_key="PROVIDENCIA", street_key=None)
    a = customer("crm:1", name_key="BAR LA PROVIDENCIA", business_type="BAR",
                 postal_code="75815", postal_code_valid=True, **common)
    b = customer("crm:2", name_key="CREMERIA LA PROVIDENCIA", business_type="CREMERIA",
                 postal_code="75196", postal_code_valid=True, **common)
    assert score_pair("customer", a, b, set())["decision"] == "no_match"


def test_clustering_never_joins_two_rfcs():
    recs = {
        "erp:1": customer("erp:1", tax_id="CEF191127515", tax_id_valid=True),
        "app:1": customer("app:1"),
        "erp:2": customer("erp:2", tax_id="GOA910503739", tax_id_valid=True),
    }
    pairs = {
        ("app:1", "erp:1"): {"left_key": "app:1", "right_key": "erp:1", "decision": "match", "rule": "scored", "score": 0.9},
        ("app:1", "erp:2"): {"left_key": "app:1", "right_key": "erp:2", "decision": "match", "rule": "scored", "score": 0.85},
    }
    clusters, blocked = cluster("customer", recs, pairs)
    assert clusters["app:1"] == clusters["erp:1"] != clusters["erp:2"]
    assert len(blocked) == 1
