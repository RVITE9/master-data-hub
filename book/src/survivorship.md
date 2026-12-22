# Survivorship and lineage

Once records are grouped, the golden record takes each attribute from the source best placed to know it. The rules are in `config/survivorship.yml`.

The thinking behind the customer rules:

- **Legal name** comes from the ERP, because billing is where the legal entity is checked.
- **Trade name** comes from the CRM first, then the app, because that is the name on the store front.
- **RFC** is the most frequent valid value, so one mistyped copy doesn't win.
- **Address** is the most recently updated complete address from the ERP or the CRM. Street, postal code, city and state are taken **from the same record**, so a golden address is never stitched together from two places.
- **Phone** is the most frequent valid number; **email** the most recent valid one.

For products, the PIM wins for name, brand, category and net content, because it is the product system of record. The GTIN is the most frequent valid barcode. The ERP material code is the most recent active one, so a blocked promotional code never becomes the reference.

## Lineage

Every golden attribute is stored in `mdm.<domain>_lineage` with the source record it came from and the rule that chose it. This is what lets a data owner answer "why does the golden record say this?" without reading code:

```
$ python explain.py CUS-000204

Golden record
  legal_name    DISTRIBUIDORA LA VICTORIA SA DE CV   erp:1001631     source priority (erp)
  trade_name    Restaurante La Victoria              crm:001A001153  source priority (crm, app)
  street        C. Allende 2416                      crm:001A001153  most recent update
  postal_code   37570                                crm:001A001153  same record as the rest of the address
  phone         5587162316                           crm:001A001153  most frequent (3 of 3 records), valid values only
  ...
```

## The rules as configured

{{#include generated/survivorship.md}}
