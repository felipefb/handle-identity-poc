# Example sources

All records are invented. No identity crosswalk or exchange-rate feed is supplied.

| Source | Location | Shape |
| --- | --- | --- |
| Brújula Seguros | `lab/portal.py`; live books in `lab/brujula/<date>/<broker>/` | Customers, policies and receipts; JSON, ISO dates, USD decimal text |
| Nightly Brújula files | `captures/<date>/brujula/<broker>/` | Files saved by a capture run; `source_as_of` is the date obtained |
| Aurora Demo | `fixtures/aurora/<date>/` | `pessoas`, `apolices`, `cobrancas`; semicolon CSV, Portuguese vocabulary, day/month/year, BRL decimal comma |
| Broker CRM | `fixtures/crm/<broker>/<date>/` | Contacts, policies and activities; comma CSV, broker-entered values |
| Account history | `captures/history.json` | One daily result per carrier/account, 2–9 November; state, attempted time and available source date |
| Run results | `captures/<date>/status.json` | The history entries for that date |
| Cima | `fixtures/cima/sample-book.jsonl` | Optional next-carrier sample with nested parties, capacities and charges; partial field guide beside it |

`ok` is a completed capture. `code_required` waits for the broker’s inbox code. `failed` records a technical failure.
`credentials_expired` requires an upload credential replacement. `late_delivery` means a file missed the cutoff.
Each non-ok result names the team able to take the next step: broker, operations or engineering.

The full books are supplied for 2 and 9 November 2026. The same identifier text can occur in different carrier or
broker scopes. A missing row does not by itself say why it is absent. Read `source-notes/` for field meanings.
The week includes payments, revised receipts and additional installments. Brújula's 9 November Alder policy
`P-6412` has endorsement `EN-62481`, recorded in its `endorsements` field and included in its premium, with an extra-cover installment of USD 84.75, due 7 November, alongside the original schedule.
The analogous new entries in the other books are additional installments, not replacements.

`rules/registry.json` is a registry the team started. `lake/` holds the weekly broker query.
