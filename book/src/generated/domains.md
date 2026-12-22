### Customer

Businesses we sell to, from small neighborhood stores to regional chains.

| | |
|---|---|
| Owner (accountable) | Commercial Finance |
| Steward (day to day) | Customer Master Data team |
| System of record | erp |
| Review queue target | 5 working days |
| Critical attributes | legal_name, tax_id, street, postal_code, phone, email |

| Source | System | Source owner | Key |
|---|---|---|---|
| `erp` | ERP, billing and credit | Credit and Collections | `customer_no` |
| `crm` | CRM, accounts created by the sales force | Sales Operations | `account_id` |
| `app` | B2B ordering app, self sign-up | E-commerce | `user_id` |

### Product

Items we sell, one record per sellable unit (brand, variant and pack size).

| | |
|---|---|
| Owner (accountable) | Category Management |
| Steward (day to day) | Product Data team |
| System of record | pim |
| Review queue target | 3 working days |
| Critical attributes | product_name, brand, gtin, net_content |

| Source | System | Source owner | Key |
|---|---|---|---|
| `erp` | ERP, material master | Supply Chain Planning | `material` |
| `pim` | PIM, product information | Category Management | `product_id` |
| `dist` | Wholesaler catalog feed | Wholesale channel team | `dist_code` |
