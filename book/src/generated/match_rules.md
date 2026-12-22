### Customer

Blocking keys: `tax_id`, `email`, `phone`, `postal_code`, `name_block`.

| Rule | Kind | What it means |
|---|---|---|
| `same_tax_id` | match on its own | Same valid tax ID (RFC). The generic RFC never counts. |
| `conflict_tax_id` | never merge | Two different valid RFCs are two legal entities. |

| Feature | Weight | Comparison | Counts as agreeing at |
|---|---:|---|---:|
| name | 0.35 | name | 0.92 |
| phone | 0.25 | exact | 1.00 |
| email | 0.15 | exact | 1.00 |
| street | 0.15 | fuzzy | 0.90 |
| postal_code | 0.10 | exact | 1.00 |

Merged automatically at a score of **0.82** or more, with at least 2 agreeing features and an evidence weight of 0.25 or more. Sent to a steward from **0.62**. Pairs with less than 0.20 of evidence are kept apart. An email or phone used by more than 2 differently named businesses is treated as shared and ignored.

### Product

Blocking keys: `gtin`, `brand_content`.

| Rule | Kind | What it means |
|---|---|---|
| `same_gtin` | match on its own | Same valid barcode (GTIN). |
| `conflict_gtin` | never merge | Two different valid GTINs are two products. |

| Feature | Weight | Comparison | Counts as agreeing at |
|---|---:|---|---:|
| description | 0.60 | tokens | 0.90 |
| brand | 0.15 | exact | 1.00 |
| net_content | 0.25 | exact | 1.00 |

Merged automatically at a score of **0.94** or more, with at least 3 agreeing features and an evidence weight of 0.80 or more. Sent to a steward from **0.8**. Pairs with less than 0.60 of evidence are kept apart. 
