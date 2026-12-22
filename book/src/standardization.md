# Standardization

Standardization turns each source's record into one shape per domain (`std.customer`, `std.product`) and puts every value in a form that can be compared. The lists it uses are in `config/standardization.yml`, so a new abbreviation or legal suffix is a configuration change.

## Customers

| Value | What happens | Example |
|---|---|---|
| Name | Upper case, no accents or punctuation, legal suffix removed, abbreviations expanded. | `Comercializadora El Faro, S. A. de C. V.` → `COMERCIALIZADORA EL FARO` |
| Core name | The name without the kind of business and without articles. This is the part that identifies the business. | `Abts. La Esperanza` → `ESPERANZA` |
| Name kind | `company`, `person` or `trade`. An individual's legal name in the ERP can't be compared with a store name, and the match rules need to know that. | `LUIS PÉREZ DÍAZ` → `person` |
| RFC | Upper case, checked against the RFC format and a real date. The generic RFCs are marked invalid. | `XAXX010101000` → invalid |
| Phone | Ten digits, country and mobile prefixes removed. | `+52 1 55 1234 5678` → `5512345678` |
| Postal code | Five digits; a lost leading zero is restored. | `6600` → `06600` |
| Street | One spelling per street type. | `Av. Juárez 120`, `AVENIDA JUAREZ 120` → `AV JUAREZ 120` |
| State | From the ERP code, the CRM text, or the postal code range when nothing else says it. | `44100` → `Jalisco` |

The CRM's free-text address is split into street, neighborhood, city and postal code.

## Products

| Value | What happens | Example |
|---|---|---|
| Description | Brand, pack size and filler words removed, abbreviations expanded. | `Bebida Alba Lim 600ml` → `LIMON` |
| Brand | Found in the description using the PIM's brand list, since the PIM owns brands. | `CERRO AZUL CHILE Y LIMON 45G` → `Cerro Azul` |
| Net content | One unit per dimension. | `2L`, `2000 ML` → `2000 ml` |
| GTIN | Check digit verified; a 14-digit code with a leading zero becomes the 13-digit GTIN. | `07501386084156` → `7501386084156` |
| Category | Every source's label mapped to one list. | `BEBIDAS`, `Bebidas` → `Beverages` |

## Nothing is dropped

A value that fails validation stays in `std` with its flag set to false. It is not used as evidence, it never wins survivorship, and the [quality rules](quality.md) count it against the system it came from. Fixing it is the job of that system's owner, at the origin.
