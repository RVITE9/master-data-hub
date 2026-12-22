# From this repository to an MDM platform

This project is deliberately small so the ideas are visible. In a company the same pieces map onto an MDM platform (SAP MDG, Informatica, Reltio, Profisee, Stibo) or onto a lakehouse such as Databricks or Microsoft Fabric with a stewardship application on top. What changes and what doesn't:

| Concern | In this repository | In production |
|---|---|---|
| Sources | CSV extracts | Change data capture or scheduled extracts from ERP, CRM, e-commerce, PIM and partners |
| Standardization | Python with reference lists in YAML | The platform's cleansing rules, plus address and tax ID validation services (SEPOMEX postal codes, SAT RFC lookup) |
| Matching | Weighted rules, blocking, conflicts | The platform's match engine, tuned with the same ideas; often a probabilistic model trained on steward decisions |
| Golden record | Rebuilt each run, IDs kept in a registry | Persistent hub with history, events published when a record is created, merged or split |
| Stewardship | Queue table and a YAML file of decisions | Stewardship screens with work queues, service levels and an approval flow |
| Quality | Rules in YAML, results in an audit table | The same rules in the platform or in the lakehouse, with alerts to source owners and a trend dashboard |
| Distribution | `mdm.*` tables | Golden records and cross-references published back to ERP, CRM and analytics, usually through APIs or events |

Three things stay the same whatever the tool:

1. Someone accountable owns each domain and approves the rules.
2. Every merge and every value can be explained.
3. Match quality is measured on a labeled sample, not assumed.

A note on migrations: an ERP migration is the best moment to start an MDM program, and the worst moment to find out how many duplicates the customer master really has. Running a hub like this one against the legacy extracts before the cut-over tells you how many golden records to expect, which records need a steward, and which source defects to fix before they are loaded into the new system.
