### Customer

| Attribute | Strategy | Sources, in order | Notes |
|---|---|---|---|
| legal_name | source priority | erp |  |
| trade_name | source priority | crm, app | case fixed |
| tax_id | most frequent | erp, crm | valid values only |
| segment | source priority | crm |  |
| street | most recent | erp, crm | taken with the rest of the address |
| postal_code | most recent | erp, crm | taken with the rest of the address |
| city | most recent | erp, crm | taken with the rest of the address |
| state | most recent | erp, crm | taken with the rest of the address |
| phone | most frequent | erp, crm, app | valid values only |
| email | most recent | app, crm | valid values only |

### Product

| Attribute | Strategy | Sources, in order | Notes |
|---|---|---|---|
| product_name | source priority | pim, erp, dist |  |
| brand | source priority | pim, erp, dist |  |
| category | source priority | pim, erp, dist |  |
| gtin | most frequent | pim, erp, dist | valid values only |
| net_content | source priority | pim, erp, dist |  |
| erp_material | most recent | erp | prefers status ACTIVE |
