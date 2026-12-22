# Sources and their habits

Every system captures the same customer for a different reason, and that reason shapes the data. Matching works better when the rules are written with those habits in mind.

## Customers

| System | Why it has the customer | Habits |
|---|---|---|
| **ERP** (billing and credit) | To invoice and give credit. | Legal name, often in capitals, with or without "S.A. de C.V." in any of its spellings. For individuals the legal name is the owner's name, not the store's. RFC is almost always there, but about 5% is the generic RFC used for customers who didn't give one. Structured address, sometimes years old. Occasionally a second customer number opened for the same business. |
| **CRM** (sales force) | To visit and sell. | Trade name as the sales rep wrote it, abbreviations included ("Abts.", "Misc."). Address in one free-text field. Contact email for about three quarters of accounts. Accounts sometimes opened twice. |
| **Ordering app** (self sign-up) | To take orders online. | Store name as the owner typed it, often in lower case. Mobile number with country code. Email always. No RFC, no street. |

## Products

| System | Why it has the product | Habits |
|---|---|---|
| **ERP** (material master) | To plan, buy and ship. | Short upper-case descriptions with abbreviations ("ALBA LIM 355ML"). Barcode usually there, a few with a wrong check digit. Old promotional material codes kept alive next to the active one. |
| **PIM** (product information) | To describe and sell the item. | Clean names, brand, category and net content. The system of record for product attributes. |
| **Wholesaler catalog** | The wholesaler's own listing of our items. | Spanish descriptions with an extra word ("Bebida", "Botana"), the occasional typo, barcodes missing on about one in eight items, some padded to 14 digits. |

## Defects planted on purpose

The generator (`mdh/generate.py`) creates true entities first and then each system's view of them, with the defects above plus a few that cause real trouble in production:

- **Moved customers.** Some customers changed address. Older records keep the old one, so the address disagrees between systems.
- **A shared contact.** An accountant who files for several small clients gave her own email to all of them. Matching on email alone would merge unrelated businesses.
- **Same name, different business.** With forty common names ("La Esperanza", "San Judas", "El Sol") spread over 1,500 customers, many unrelated stores share a name, sometimes in the same city.
- **Typos in identifiers.** A few RFCs and barcodes have one character wrong, which can look like a different, valid identifier.

The true entity behind each source record goes to `data/truth/entities.csv`. The pipeline never reads it. Only the [evaluation](evaluation.md) does.
