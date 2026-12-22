from mdh import standardize as s


def test_rfc_validation():
    assert s.tax_id("pedl830403fd5") == ("PEDL830403FD5", True)       # person, lower case
    assert s.tax_id("CEF191127515") == ("CEF191127515", True)          # company
    assert s.tax_id("XAXX010101000") == ("XAXX010101000", False)       # generic RFC is never an identifier
    assert s.tax_id("PEDL831403FD5")[1] is False                       # month 14
    assert s.tax_id("PEDL830403FD") [1] is False                       # too short
    assert s.tax_id("") == (None, False)


def test_phone_and_postal_code():
    assert s.phone("+52 1 5512345678") == ("5512345678", True)
    assert s.phone("(55) 1234-5678") == ("5512345678", True)
    assert s.phone("1234") == ("1234", False)
    assert s.postal_code("1234") == ("01234", True)  # leading zero lost in a spreadsheet


def test_names():
    assert s.name_key("COMERCIALIZADORA EL FARO S.A. DE C.V.") == "COMERCIALIZADORA EL FARO"
    assert s.name_key("Comercializadora El Faro, S. A. de C. V.") == "COMERCIALIZADORA EL FARO"
    assert s.core_key(s.name_key("Abts. La Esperanza")) == "ESPERANZA"
    assert s.business_type(s.name_key("Mini Super Doña Lupe")) == "MINISUPER"
    assert s.name_kind("JUAN PEREZ LOPEZ", "erp") == "person"
    assert s.name_kind("OPERADORA LOS PINOS SA DE CV", "erp") == "company"
    assert s.name_kind("Tienda Los Pinos", "crm") == "trade"


def test_streets_agree_across_spellings():
    assert s.street("Av. Juárez 120") == s.street("AVENIDA JUAREZ 120") == "AV JUAREZ 120"
    assert s.street("C. Hidalgo 3") == "CALLE HIDALGO 3"


def test_state_from_postal_code():
    assert s.state_from_postal_code("44100") == "Jalisco"
    assert s.state_from_postal_code("06600") == "Ciudad de México"


def test_gtin():
    assert s.gtin("7501386084156") == ("7501386084156", True)
    assert s.gtin("07501386084156") == ("7501386084156", True)  # GTIN-14 with a leading zero
    assert s.gtin("7501386084157")[1] is False                  # wrong check digit


def test_net_content():
    assert [s.net_content(x) for x in ["2L", "1.5 L", "355ml", "2000 ML", "1 kg"]] == [
        "2000 ml", "1500 ml", "355 ml", "2000 ml", "1000 g"]


def test_product_key():
    assert s.product_key("Bebida Alba Lim 600ml PROMO", ["Alba"]) == ("LIMON", "Alba")
    assert s.product_key("CERRO AZUL CHILE Y LIMON 45G", ["Cerro Azul"]) == ("CHILE Y LIMON", "Cerro Azul")
