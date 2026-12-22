| Rule | Domain | Type | Target | Severity | Owner |
|---|---|---|---:|---|---|
| `erp_customer_rfc_present` | customer | completeness of `tax_id` (source = 'erp') | 95% | warning | Credit and Collections |
| `erp_customer_rfc_valid` | customer | validity of `tax_id` (source = 'erp') | 95% | warning | Credit and Collections |
| `crm_customer_email_present` | customer | completeness of `email` (source = 'crm') | 80% | warning | Sales Operations |
| `crm_customer_postal_code_present` | customer | completeness of `postal_code` (source = 'crm') | 75% | warning | Sales Operations |
| `customer_phone_valid` | customer | validity of `phone` | 98% | warning | Customer Master Data team |
| `customer_email_valid` | customer | validity of `email` | 99% | warning | Customer Master Data team |
| `customer_records_linked_once` | customer | linked once | none allowed | error | Customer Master Data team |
| `golden_customer_rfc_unique` | customer | unique of `tax_id` | none allowed | error | Commercial Finance |
| `golden_customer_has_name` | customer | condition | 100% | error | Customer Master Data team |
| `golden_billed_customer_has_rfc` | customer | completeness of `tax_id` (sources LIKE '%erp%') | 95% | warning | Commercial Finance |
| `erp_material_gtin_valid` | product | validity of `gtin` (source = 'erp') | 95% | warning | Supply Chain Planning |
| `dist_catalog_gtin_present` | product | completeness of `gtin` (source = 'dist') | 90% | warning | Wholesale channel team |
| `product_records_linked_once` | product | linked once | none allowed | error | Product Data team |
| `golden_product_gtin_unique` | product | unique of `gtin` | none allowed | error | Category Management |
| `golden_product_gtin_present` | product | completeness of `gtin` | 100% | warning | Category Management |
| `golden_product_net_content_present` | product | completeness of `net_content` | 100% | error | Product Data team |
